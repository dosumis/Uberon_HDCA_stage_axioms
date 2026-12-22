# Architecture

The system as it stands on branch `timing-souffle-poc` (2026-11-10): what it does, and how it
is built. Known weaknesses and the plan to address them are in
[timing-critique.md](timing-critique.md); the design rationale is in
[timing-individuals.md](timing-individuals.md).

---

# Part 1: Functional specification

## 1. Purpose

Record **when anatomical structures exist during human development**, with evidence, and
reason over those records together with Uberon's anatomical relations.

## 2. Who uses it, and for what

| user | wants |
|---|---|
| curator of stage bounds | to add a claim with evidence, and be stopped if the evidence does not check out |
| Uberon editor | sourced, taxon-scoped stage axioms to merge; a list of Uberon relations that contradict the timing data |
| atlas annotator (HDCA) | to know whether a tissue term can apply at a sample's stage, and what else could |
| ontology engineer | answers to timing questions: does A exist with B, what develops from X and when |

## 3. Functions

### F1. Curate stage bounds

- **Input:** one row per claim in `src/axioms.tsv`: structure, taxon, predicate, stage,
  whether the onset is a point or progressive, evidence, source, curator, status.
- **Rules enforced:**
  - a row is well-formed (identifiers, predicate matches onset type, stage ontology matches
    taxon, no duplicate or contradictory bounds on one structure);
  - every identifier exists and carries the label written beside it;
  - a row cannot be `accepted` without a source;
  - `curator: latent` (from model background knowledge) never counts as sourced.
- **Output:** a validated table. 174 live rows over 113 structures today; 60 carry a quoted
  passage.

### F2. Verify evidence when it is written

- **Input:** evidence records in `src/evidence/*.json`: the source's exact words, the stage and
  section they come from, whether the source hedges.
- **Behaviour:** a write to an evidence file is blocked if a quote is not verbatim in the cited
  document, is filed under the wrong stage, sits beside an identifier whose label is not its
  own, or is a hedged passage recorded as unhedged. Each refusal names the fix.
- **Limit:** it proves a quote was copied, not that it supports the claim.

### F3. Publish taxon-scoped axioms

- **Output:** OWL axioms of the form *(structure and in_taxon some Homo sapiens) SubClassOf
  existence_starts_during some stage*, each annotated with its evidence.
- **Supporting outputs:** a named class for each scoped expression, so the bounds can be
  materialised and inherited by subclasses; a round-trip extract proving the table survives OWL
  generation; a count of how many Uberon terms the bounds reach.
- **Contribution package:** sourced rows only, as OWL plus a review table (`contribution/`).

### F4. Reason over timing

- **Inputs:** the curated bounds; Uberon's `develops_from`, `directly_develops_from`,
  `transformation_of`, `immediate_transformation_of`, `part_of` and `SubClassOf` axioms;
  HsapDv's stage order; a list of axioms to withhold.
- **Outputs, per run:**
  - **conflicts:** pairs of bounds that cannot both hold, with the path of relations between
    them and the source of every statement;
  - **derived bounds:** for each structure's start and end, the tightest stage bounds that
    follow, marked *new* if not already implied by its own statements;
  - **Allen view:** possible interval relations for related pairs (report only).
- **Behaviour on conflict:** the first pass reports conflicts. Later passes withhold the axioms
  involved and recompute, so bounds come from a consistent remainder.
- **Options:** withhold the part_of containment reading; read `directly_develops_from` as RO
  defines it.

### F5. Answer timing queries

Example queries, each a short rule file: could two structures coexist; what develops from a
structure and when; what is present during a stage; what must exist before a structure starts;
the parts of a structure that exist at a stage (prototype). Answers are *certainly*, *possibly*
or *never / absent*.

### F6. Check atlas annotations (HDCA)

- **Input:** HDCA's library table with a Uberon tissue and an HsapDv stage per library;
  optionally EHDAA2's stage bounds, imported through Uberon cross-references.
- **Output:** for each annotated (tissue, stage): absent, present throughout, or possible; and
  for the last two kinds, developmentally related terms that exist at that stage.
- **Policy:** the annotator's choice stands. The system suggests alternatives.

### F7. Source evidence (agent skills)

- `stage-evidence`: find and verify quotes in a local stage-by-stage corpus of O'Rahilly &
  Müller (1987), with a synonym table for terms the book names differently.
- `fetch-wiki-info-api`: retrieve Wikipedia and Wikidata content, with rules against
  cross-species timings.

## 4. What it does not do

- It handles one taxon per run, and only human is populated.
- It does not write derived bounds or conflicts back into OWL.
- It cannot state that a structure persists ("still present at stage S").
- It does not rank or minimise the repair of a conflict.
- It has no service or user interface. Everything is files and `make`.

---

# Part 2: Technical specification

## 5. Components and data flow

```mermaid
flowchart TD
  subgraph curated["Curated sources (hand-edited)"]
    T[src/axioms.tsv]
    EV[src/evidence/*.json]
    W[src/timing/withheld.tsv<br/>src/timing/individuate.tsv]
  end
  subgraph external["External"]
    U[Uberon base + uberon.obo]
    H[HsapDv]
    E2[EHDAA2]
    HD[HDCA Tier 1 table]
    C[O'Rahilly corpus<br/>.evidence-cache]
  end
  HK[Write hook<br/>verify_evidence.py] -. blocks bad writes .-> EV
  C --> HK
  T --> PY[taxon_stage: check, validate, build, scope]
  PY --> AX[build/axioms.ofn<br/>GCIs + evidence]
  PY --> SC[build/scoped.ofn]
  AX --> EX[expand.ru] --> MAT[materialise<br/>ROBOT / relation-graph]
  U --> MAT
  SC --> MAT
  MAT --> MF[build/merged-full.owl]
  AX --> SP[SPARQL export<br/>sparql/timing/*.rq]
  SC --> SP
  MF --> SP
  H --> SP
  E2 --> SP
  HD --> LD[taxon_stage.hdca] --> F
  W --> F
  SP --> F[(facts<br/>CSV/TSV)]
  F --> DL[Soufflé<br/>datalog/timing.dl]
  DL --> OUT[(conflicts, bounds,<br/>presence, suggestions)]
  DL -- withhold_next --> F
  AX --> CT[contribute] --> CP[contribution/]
```

## 6. Layers

### 6.1 Source of truth

| file | role | schema |
|---|---|---|
| `src/axioms.tsv` | every stage-bound claim | `schema/axioms.schema.json`; rules in `src/taxon_stage/model.py` |
| `src/evidence/*.json` | quoted passages behind sourced claims | `schema/evidence.schema.json` |
| `docs/countability/*.tsv` | how many structures each term denotes (roadmap 1.4) | `schema/countability.schema.json` |
| `src/timing/withheld.tsv` | axioms left out of every timing run, with reason | columns: why, reason, curator, date |
| `src/timing/individuate.tsv` | terms tagged one-per-embryo (empty today) | columns: uberon_id, uberon_label, individuate, curator, date, note |

Everything under `build/` is generated and disposable.

### 6.2 Python package `src/taxon_stage/` (no required dependencies)

| module | does |
|---|---|
| `model.py` | row dataclass; structural checks |
| `validate.py` | online identifier and label check against OLS, cached |
| `build.py` | table → OWL functional syntax (annotated GCIs) |
| `scope.py`, `descendants.py`, `taxon_subset.py` | which terms get a scoped class: reasoned descendants of axiom subjects, within Uberon's human subset |
| `reach.py` | counts terms carrying a bound after materialisation |
| `support.py` | whether a row's evidence bears on that specific claim |
| `contribute.py` | packages sourced rows for Uberon |
| `hdca.py` | HDCA table → `sample.csv` facts (I/O only) |
| `cli.py` | `check`, `validate`, `build`, `contribute`, `scope` |

No module draws a temporal conclusion.

### 6.3 OWL pipeline (ROBOT, relation-graph)

| step | tool | input → output |
|---|---|---|
| name each GCI's left-hand side | `sparql/expand.ru` | `axioms.ofn` → `expanded.ttl` |
| check nothing failed to expand | `sparql/checks/unexpanded-gci.rq` | must be empty |
| round trip | `robot materialize` (ELK), `sparql/extract.rq` | → `extracted.csv` |
| full materialisation | `robot merge`, `relation-graph` | Uberon + scoped + axioms → `merged-full.owl`, `rg-out.tsv` |
| class-level order check | `sparql/checks/monotonicity.rq` | query |

### 6.4 Fact export (`sparql/timing/`, run by ROBOT)

| query | reads | fact relation |
|---|---|---|
| `bound.rq` | `axioms.ofn` | `bound(x, pred, stage, why)` |
| `seed.rq` | `scoped.ofn` | `seed(x)` |
| `edge.rq` | `merged-full.owl` | `edge(x, rel, y, why)`: five relations plus SubClassOf, Uberon to Uberon |
| `stage_rel.rq` | `hsapdv.owl` | `stage_rel(a, rel, b, why)` |
| `label.rq` | both | `label(id, label)` |
| `ehdaa2_bound.rq`, `uberon_ehdaa2.rq` | `ehdaa2.owl`, `merged-full.owl` | EHDAA2 bounds and cross-references |

Identifiers are CURIEs. Every fact that states an axiom carries `why`, a text naming the axiom
and, for curated bounds, its curator.

### 6.5 Reasoner (`datalog/`, Soufflé 2.5)

The reasoner reads facts about nodes. `framework/templates/to_facts.py` makes them from the
class-level facts above, on every pass: it applies withholding, chooses the node set, and
copies class axioms down to subclasses with keys `<base> | inherited by <node>`. It writes
`node`, `node_bound`, `node_rel`, `node_subclass`, `stage_rel` and `fact_key` (roadmap 1.3).
Applications add nodes and bound sources through its arguments, not by editing it.

| file | content |
|---|---|
| `semantics.dl` | point type (start/end of structure, start/end of stage); node-fact inputs; **one rule per relation** producing `le(a, b, why)` and `lt(a, b, why)` |
| `network.dl` | closure `path` (≤) and `spath` (<); conflicted points; conflict explanation as *excursions* (bound → relation path → bound, against the stage frame) and structural cycles; tightest lower and upper stage per point |
| `report.dl` | labelled outputs; new-versus-implied bounds; conflict summary and per-axiom view; axioms to withhold next; Allen view |
| `timing.dl` | includes the above |
| `queries/*.dl` | example queries; include `timing.dl` |

**Applications** (`atlas/applications/<name>/`, roadmap 1.7) are human-atlas code built on
the reasoner: each has a `to_facts.py` that calls the framework's with its own nodes and bound
sources, and a `timing.dl` that includes `datalog/timing.dl` and adds its rules.

| application | content |
|---|---|
| `hdca/` (`make hdca`) | HDCA tissues as nodes; EHDAA2 bounds for HDCA-relevant terms (macro `EHDAA2`, read as written, `EHDAA2_INTENDED` or `EHDAA2_STARTS_ONLY`); `hdca.dl`: presence of annotated tissues at their stage, and suggestions; `ehdaa2.dl`: which EHDAA2 terms were imported |

**Node set.** Seeds (scoped classes, anything with a bound, and any nodes an application adds, such as annotated HDCA tissues), closed
forward: the target of any relation from a node, and every superclass of a node, is a node.

**Semantics** (the full table is in [timing-individuals.md](timing-individuals.md) §3):

| statement | constraint |
|---|---|
| every structure, every stage | start < end |
| starts during S | start(S) ≤ s < end(S) |
| starts during or after S | start(S) ≤ s |
| ends during S | start(S) ≤ e < end(S) |
| ends during or before S | e < end(S) |
| X develops_from Y | s(Y) < s(X) |
| X directly_develops_from Y | s(Y) < s(X) ≤ e(Y) |
| X transformation_of Y | e(Y) ≤ s(X) if Y is tagged one-per-embryo, else s(Y) < s(X) |
| X immediate_transformation_of Y | e(Y) = s(X) if tagged, else s(Y) < s(X) ≤ e(Y) |
| X part_of Y; X SubClassOf Y | s(Y) ≤ s(X), e(X) ≤ e(Y) |
| stage A immediately_preceded_by B | end(B) = start(A) |
| stage A preceded_by B | end(B) ≤ start(A) |
| stage A part_of B | start(B) ≤ start(A), end(A) ≤ end(B) |

**Compile-time options** (one `-M` with space-separated names; `MACROS=` in make):
`NO_H1`, `RO_2207_AS_DEFINED`, `HDCA`, `EHDAA2`, `EHDAA2_INTENDED`, `EHDAA2_STARTS_ONLY`.

**Outputs** (CSV, per pass, in `build/<run>/pass<N>/`; `out` links to the last pass):

| file | content |
|---|---|
| `conflict.csv`, `conflict_summary.csv` | conflicting bound pairs; the same merged over inherited copies |
| `conflict_path.csv`, `conflict_axiom.csv` | the relations joining each pair; the Uberon axioms behind the smallest explanation |
| `cycle.csv`, `unexplained.csv` | cycles among structures alone; conflicted points with no explanation |
| `in_conflict.csv`, `withhold_next.tsv` | structures on an explanation; axioms the next pass withholds |
| `lower_bound.csv`, `upper_bound.csv`, `bounds_report.csv` | derived bounds, by identifier and labelled |
| `allen.csv` | possible Allen relations per related pair |
| `hdca_presence.csv`, `hdca_suggestion.csv`, `ehdaa2_imported.csv` | HDCA runs only |

### 6.6 Orchestration (`Makefile`)

| target | does | needs |
|---|---|---|
| `check`, `validate` | table checks, offline and online | network for `validate` |
| `axioms`, `scoped`, `materialize` | OWL generation and round trip | ROBOT |
| `reach` | full materialisation and reach count | `UBERON=`, `UBERON_OBO=`, relation-graph |
| `facts` | SPARQL export | `build/merged-full.owl` from `reach` |
| `timing` | reasoning in passes, up to 5 | Soufflé |
| `hdca` | `timing` with HDCA and EHDAA2 facts into `build/hdca-<name>/` | `HDCA_TIER1=` path; fetches EHDAA2 |
| `contribute` | package sourced axioms | |
| `test` | pytest | Soufflé for timing tests |

The pass loop: run `to_facts.py` into `passN-nodes/`; run Soufflé on that; append `withhold_next.tsv` to a copy of the facts' `withheld.tsv`;
repeat until no axioms are returned.

### 6.7 Agent tooling (`.claude/`)

| item | role |
|---|---|
| `hooks/verify_evidence.py` | PreToolUse hook on Write/Edit: replays the edit, verifies whole evidence records against the corpus |
| `skills/stage-evidence/` | corpus search and quote verification; `SYNONYMS.tsv` |
| `skills/fetch-wiki-info-api/` | Wikipedia/Wikidata retrieval; species-safety rules |
| `.evidence-cache/` (untracked) | local mirror of the O'Rahilly & Müller text and a label cache |

### 6.8 Tests

| file | covers |
|---|---|
| `tests/test_model.py` | table rules; OWL generation; scoped-class inheritance on a mini Uberon |
| `tests/test_timing.py` | 13 fixtures in `tests/timing/cases/`: input facts, expected outputs, optional macros |
| `tests/test_timing_oracle.py` | 180 random networks against a brute-force solver that shares no code with the reasoner |

## 7. External dependencies

| dependency | version in use | used for |
|---|---|---|
| Python | ≥ 3.11, via `uv` | package, tests |
| ROBOT | on PATH | OWL merge, reasoning (ELK), SPARQL |
| relation-graph | on PATH | materialising existential edges |
| Soufflé | 2.5 | timing reasoner |
| Uberon | 2026-10-01 (base OWL, and OBO for taxon subsets) | relations, hierarchy |
| HsapDv | 2025-01-23 | stages |
| EHDAA2 | OBO PURL | second source of bounds (HDCA runs) |
| OLS, Ubergraph | online | label validation; descendants |
| HDCA_metadata repo | sibling checkout | annotations |

## 8. Measured size and performance

| | PoC | HDCA run |
|---|---:|---:|
| structures (nodes) | 778 | 1,042 |
| points | 2,032 | 2,560 |
| entailed orderings (`path`) | 1.11 million | 1.27 million |
| closure time | about 1.7 s | about 1.8 s |
| one full pass | about 14 s, of which 12 s is the Allen view | not timed separately; fact export plus two passes took about 75 s |

Storage grows with the square of the number of points. See
[timing-critique.md](timing-critique.md) §6.

## 9. Conventions

- **Identifiers.** CURIEs in facts. Scoped classes:
  `https://w3id.org/taxon-stage-axioms/scoped/{TERM}-{TAXON}`.
- **Provenance.** `curator: latent` marks unverified model knowledge everywhere it appears.
- **Reasoning lives only in `datalog/`.** Python, SPARQL and make move data.
- **Options are explicit.** Every assumption that can be switched has a named macro.
