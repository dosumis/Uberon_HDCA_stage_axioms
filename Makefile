# Pipeline: table -> GCIs -> named classes -> reasoning -> materialised table.
#
# The table is the only hand-edited file. Everything in build/ is disposable.

ROBOT ?= robot
PY    ?= PYTHONPATH=src uv run --no-project python -m taxon_stage.cli
TAXON ?= NCBITaxon:9606
TAXON_LABEL ?= Homo sapiens

TABLE  := src/axioms.tsv
BUILD  := build

.PHONY: all check validate axioms scoped materialize reach facts timing hdca contribute test clean FORCE
all: check validate axioms

check:                         ## structural validation of the table
	$(PY) check $(TABLE)

# Online, and so kept separate from `check`: identifiers are resolved against
# OLS through OAK and the answers cached, so this is slow once and instant
# after. A label that disagrees with its identifier is the one error that
# reads perfectly and corrupts everything built downstream.
validate:                      ## check every identifier/label pair against the ontology
	$(PY) validate $(TABLE)

$(BUILD)/axioms.ofn: $(TABLE) src/taxon_stage/build.py
	$(PY) build $(TABLE) -o $@

axioms: $(BUILD)/axioms.ofn    ## the contribution: GCIs with evidence annotations

# Mint a named class for each GCI's anonymous left-hand side. Runs on any
# ontology carrying GCIs of this shape, which is the point -- once these axioms
# are in Uberon, this same step is what makes them queryable.
$(BUILD)/expanded.ttl: $(BUILD)/axioms.ofn sparql/expand.ru
	$(ROBOT) query --input $< --update sparql/expand.ru --output $@
	$(ROBOT) query --input $@ --query sparql/checks/unexpanded-gci.rq $(BUILD)/unexpanded.csv
	@test $$(wc -l < $(BUILD)/unexpanded.csv) -le 1 || \
	  (echo "FAIL: taxon-scoped GCIs did not expand; see $(BUILD)/unexpanded.csv" && exit 1)

# Scope expansion is the second, population-driven job: a bound on a parent
# only reaches a child if the child also has a scoped class. The population is
# the reasoned subClassOf descendants of the axiom subjects, intersected with
# Uberon's computed taxon subset -- 310 classes, not 13195. Terms outside that
# set can never inherit anything, so scoping them is waste.
$(BUILD)/scoped.ofn: $(TABLE) src/taxon_stage/scope.py src/taxon_stage/descendants.py
	$(PY) scope $(TABLE) -o $@ --taxon "$(TAXON)" \
	  $(if $(UBERON_OBO),--uberon-obo $(UBERON_OBO),)

scoped: $(BUILD)/expanded.ttl $(BUILD)/scoped.ofn

# The standalone round trip: no Uberon, no extra tools, runs per commit.
# Proves the table survives OWL generation, expansion and materialisation.
$(BUILD)/extracted.csv: $(BUILD)/expanded.ttl sparql/extract.rq
	$(ROBOT) materialize --input $(BUILD)/expanded.ttl --reasoner ELK --output $(BUILD)/materialized.ofn
	$(ROBOT) query --input $(BUILD)/materialized.ofn --query sparql/extract.rq $@

materialize: $(BUILD)/extracted.csv  ## round trip without Uberon (ROBOT only)
	@echo "extracted $$(( $$(wc -l < $(BUILD)/extracted.csv) - 1 )) rows"

# The real run. Needs UBERON=path/to/uberon-base.owl and relation-graph on PATH.
# ROBOT's materialize gives the non-redundant form only; relation-graph gives
# the closure, and is what Ubergraph itself uses -- so local numbers and
# Ubergraph numbers are comparable rather than merely similar.
# UBERON_OBO is the full uberon.obo release, read only for its computed taxon
# subset tags. They are absent from uberon-base.owl and from Ubergraph, so there
# is no way to get them from the files the rest of the build uses.
#
# Descendants come from Ubergraph and are cached in build/descendants.json; the
# cache records which subjects it was computed for, so adding an axiom
# invalidates it rather than silently returning a too-small set.
$(BUILD)/rg-out.tsv: $(BUILD)/axioms.ofn $(BUILD)/scoped.ofn
	@test -n "$(UBERON)" || (echo "set UBERON=path/to/uberon-base.owl" && exit 1)
	@test -n "$(UBERON_OBO)" || echo "warning: UBERON_OBO unset; scoping terms \
	  that cannot exist in $(TAXON_LABEL), whose bounds are vacuous"
	$(ROBOT) merge --input $(UBERON) --input $(BUILD)/scoped.ofn \
	  --input $(BUILD)/axioms.ofn --output $(BUILD)/merged-full.owl
	relation-graph --ontology-file $(BUILD)/merged-full.owl --output-file $@ \
	  --mode TSV --properties-file sparql/existence-properties.txt --obo-prefixes true

reach: $(BUILD)/rg-out.tsv     ## how many Uberon terms the axioms actually reach
	PYTHONPATH=src uv run --no-project python -m taxon_stage.reach $(BUILD)/rg-out.tsv $(TABLE)

# Timing of existence, relative to other structures (docs/timing-individuals.md).
# SPARQL moves facts out of the artefacts; TO_FACTS turns them into facts about
# nodes (passN-nodes/); PROGRAM reasons over them. Applications set both
# (atlas/applications/; see `make hdca`).
# Needs build/merged-full.owl from `make reach`, and souffle on PATH.
TIMING := $(BUILD)/timing
FACTS  := $(TIMING)/facts
HSAPDV_URL ?= http://purl.obolibrary.org/obo/hsapdv.owl
SOUFFLE_FLAGS ?=
# Soufflé takes one -M with space-separated macros: MACROS="NO_H1 RO_2207_AS_DEFINED".
MACROS ?=
TO_FACTS ?= framework/templates/to_facts.py
PROGRAM ?= datalog/timing.dl

$(BUILD)/hsapdv.owl:
	curl -sSL -o $@ $(HSAPDV_URL)

$(FACTS)/bound.csv: $(BUILD)/axioms.ofn sparql/timing/bound.rq
	@mkdir -p $(FACTS)
	$(ROBOT) query --input $< --query sparql/timing/bound.rq $@
$(FACTS)/fact_note.csv: $(BUILD)/axioms.ofn sparql/timing/bound_note.rq
	@mkdir -p $(FACTS)
	$(ROBOT) query --input $< --query sparql/timing/bound_note.rq $@
$(FACTS)/seed.csv: $(BUILD)/scoped.ofn sparql/timing/seed.rq
	@mkdir -p $(FACTS)
	$(ROBOT) query --input $< --query sparql/timing/seed.rq $@
$(FACTS)/edge.csv: $(BUILD)/merged-full.owl sparql/timing/edge.rq
	@mkdir -p $(FACTS)
	$(ROBOT) query --input $< --query sparql/timing/edge.rq $@
$(FACTS)/stage_rel.csv: $(BUILD)/hsapdv.owl sparql/timing/stage_rel.rq
	@mkdir -p $(FACTS)
	$(ROBOT) query --input $< --query sparql/timing/stage_rel.rq $@
$(FACTS)/label.csv: $(BUILD)/merged-full.owl $(BUILD)/hsapdv.owl sparql/timing/label.rq
	@mkdir -p $(FACTS)
	$(ROBOT) query --input $(BUILD)/merged-full.owl --query sparql/timing/label.rq $(FACTS)/label-uberon.csv
	$(ROBOT) query --input $(BUILD)/hsapdv.owl --query sparql/timing/label.rq $(FACTS)/label-hsapdv.csv
	(cat $(FACTS)/label-uberon.csv; tail -n +2 $(FACTS)/label-hsapdv.csv) > $@
$(FACTS)/%.tsv: src/timing/%.tsv
	@mkdir -p $(FACTS)
	cp $< $@

TIMING_FACTS := $(addprefix $(FACTS)/,bound.csv fact_note.csv seed.csv edge.csv stage_rel.csv label.csv \
                  individuate.tsv withheld.tsv)
facts: $(TIMING_FACTS)         ## export timing facts from the artefacts

# Runs in passes. Pass 1's conflicts are the conflict report. Each later pass
# withholds every axiom the previous pass's conflicts involve, until none
# remain; $(TIMING)/out is the last pass, whose bounds come from a consistent
# remainder. What was withheld, and why, is in each pass's facts/withheld.tsv.
# HDCA tissue annotations (docs/hdca-plan.md). HDCA_TIER1 is HDCA_metadata's
# filled Tier 1 table; its path has spaces, so it is not a make prerequisite.
HDCA_TIER1 ?= ../HDCA_metadata/reports/tier1_filled/hdca_reprocessing - Tier 1 metadata (sex+stage+tissue+pcw).csv
EHDAA2_URL ?= http://purl.obolibrary.org/obo/ehdaa2.owl
EHDAA2_MACROS ?= EHDAA2
HDCA_MACROS ?=
HDCA_RUN ?=
HDCA_FACTS := $(addprefix $(FACTS)/,sample.csv ehdaa2_bound.csv uberon_ehdaa2.csv countability.tsv)

$(BUILD)/ehdaa2.owl:
	curl -sSL -o $@ $(EHDAA2_URL)
$(FACTS)/sample.csv: FORCE
	@mkdir -p $(FACTS)
	PYTHONPATH=src python3 -m taxon_stage.hdca "$(HDCA_TIER1)" $@
$(FACTS)/ehdaa2_bound.csv: $(BUILD)/ehdaa2.owl sparql/timing/ehdaa2_bound.rq
	@mkdir -p $(FACTS)
	$(ROBOT) query --input $< --query sparql/timing/ehdaa2_bound.rq $@
$(FACTS)/uberon_ehdaa2.csv: $(BUILD)/merged-full.owl sparql/timing/uberon_ehdaa2.rq
	@mkdir -p $(FACTS)
	$(ROBOT) query --input $< --query sparql/timing/uberon_ehdaa2.rq $@
$(FACTS)/countability.tsv: docs/countability/uberon-network.tsv
	@mkdir -p $(FACTS)
	cp $< $@
FORCE:

# make hdca                      HDCA check with EHDAA2 bounds as written
# make hdca HDCA_RUN_NAME=intended HDCA_MACROS=EHDAA2_INTENDED
# make hdca HDCA_RUN_NAME=baseline EHDAA2_MACROS=
HDCA_RUN_NAME ?= written
hdca:                          ## check HDCA tissue annotations against the timing network
	$(MAKE) timing TIMING=$(BUILD)/hdca-$(HDCA_RUN_NAME) HDCA_RUN=1 \
	  TO_FACTS="atlas/applications/hdca/to_facts.py --macros \"$(strip $(EHDAA2_MACROS) $(HDCA_MACROS) $(MACROS))\"" \
	  PROGRAM=atlas/applications/hdca/timing.dl \
	  MACROS="$(EHDAA2_MACROS) $(HDCA_MACROS) $(MACROS)"

timing: $(TIMING_FACTS) $(if $(HDCA_RUN),$(HDCA_FACTS)) datalog/*.dl atlas/applications/*/*  ## reason over timing; MACROS="NO_H1" etc.
	@rm -rf $(TIMING)/pass* $(TIMING)/out
	@set -e; i=1; facts=$(FACTS); \
	while :; do \
	  out=$(TIMING)/pass$$i; mkdir -p $$out; \
	  python3 $(TO_FACTS) $$facts $$out-nodes; \
	  souffle $(SOUFFLE_FLAGS) $(if $(strip $(MACROS)),-M "$(strip $(MACROS))") -F $$out-nodes -D $$out $(PROGRAM); \
	  n=$$(( $$(wc -l < $$out/withhold_next.tsv) - 1 )); \
	  echo "pass $$i: $$(( $$(wc -l < $$out/frame_conflict_axiom.csv) - 1 )) stage relations in frame contradictions," \
	    "$$(( $$(wc -l < $$out/conflict.csv) - 1 )) conflicting bound pairs," \
	    "$$(( $$(wc -l < $$out/cycle.csv) - 1 )) structural cycle edges," \
	    "$$(( $$(wc -l < $$out/in_conflict.csv) - 1 )) structures; withholding $$n axioms"; \
	  if [ $$(wc -l < $$out/frame_conflict.csv) -gt 1 ]; then \
	    echo "WARNING: pass $$i: the stage ontology contradicts itself; its stage relations on the loop" \
	      "are withheld; bound conflicts needing those stages wait for the next pass. See $$out/frame_conflict.csv"; fi; \
	  if [ $$(wc -l < $$out/withheld_unmatched.csv) -gt 1 ]; then \
	    echo "WARNING: pass $$i: withheld entries matching no fact, so their axioms may be back in" \
	      "the run (key or source changed?). See $$out/withheld_unmatched.csv"; fi; \
	  if [ $$(wc -l < $$out/note_unmatched.csv) -gt 1 ]; then \
	    echo "WARNING: pass $$i: notes and facts do not join; bound.rq and bound_note.rq" \
	      "have drifted apart. See $$out/note_unmatched.csv"; fi; \
	  if [ $$(wc -l < $$out/unexplained.csv) -gt 1 ]; then \
	    echo "WARNING: pass $$i has conflicts no single excursion explains; see $$out/unexplained.csv"; fi; \
	  [ $$n -eq 0 ] && break; \
	  [ $$i -ge 5 ] && { echo "still conflicted after 5 passes"; exit 1; }; \
	  next=$(TIMING)/pass$$((i+1))-facts; cp -R $$facts $$next; \
	  tail -n +2 $$out/withhold_next.tsv >> $$next/withheld.tsv; \
	  facts=$$next; i=$$((i+1)); \
	done; \
	ln -sfn pass$$i $(TIMING)/out; \
	echo "bounds from pass $$i: new lower $$(grep -c ',new$$' $(TIMING)/out/lower_bound.csv)," \
	  "new upper $$(grep -c ',new$$' $(TIMING)/out/upper_bound.csv)"

contribute:                    ## package sourced axioms for submission to Uberon
	$(PY) contribute $(TABLE) -o contribution

test:
	PYTHONPATH=src uv run --no-project --with pytest --with jsonschema pytest -q tests

clean:
	rm -rf $(BUILD)
