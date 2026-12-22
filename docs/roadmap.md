# Roadmap: a reasoner, a curation framework, and species atlases

**Status: agreed direction, revised 2026-12-14.** It combines:
- the decision to separate reasoning from curation;
- the thin [reasoner contract](reasoner-contract.md) and the reasoner's
  [semantics](reasoner-semantics.md);
- the ten-step plan at the end of [timing-critique.md](timing-critique.md), referred to below
  as C1–C10;
- a track of Lean proofs;
- [relations to propose to RO](ro-proposals.md).

---

## Two models, and why the plan exists

The work rests on two models with different assumptions. Most of the plan is about moving
reasoning cleanly from the first to the second, while keeping the first for publication.

### Model 1: class-level axioms (the curation phase)

- **What exists:** classes, such as "pharyngeal arch artery 3" or "epithelium".
- **Statements:** quantified restrictions. *Example:* `arch artery 3 SubClassOf part_of some
  pharyngeal arch 3`: every arch artery 3 is part of some arch 3.
- **Timing:** taxon-scoped GCIs. *Example:* in humans, every arch artery 3 starts existing
  during CS12.
- **Reasoning:** OWL, materialised by relation-graph. Subclasses inherit restrictions,
  because that is what SubClassOf means.
- **Good for:** publishing into Uberon, where every species shares one class hierarchy.

### Model 2: the idealised atlas (Chronogeny)

- **What exists:** individuals in one idealised organism.
  - Each countable class becomes one individual (`arch-artery-3-human`), or a closed group
    (`arch-arteries-human`).
  - Open-ended classes, such as "epithelium", have no individual.
- **Statements:** plain facts between individuals, with no quantifiers. *Example:*
  `arch-artery-3 part_of arch-3`.
- **Timing:** each individual has a start and an end. Facts are comparisons between those
  points.
- **Reasoning:** the point-order closure, sound and complete. There is no inheritance:
  individuals have no subclasses.

### The translation between them

Templating does this translation, curation side.

| model 1 (classes) | model 2 (individuals) |
|---|---|
| C SubClassOf R some D, both one per organism | c R d |
| C SubClassOf R some D, D a closed group | c R d-group: some member |
| an axiom on a group class C | holds of every member of C |
| C SubClassOf D, both countable, D a group | c member_of d-group |
| an open class ("epithelium") | no individual; its axioms carry down to its countable subclasses |
| a human-scoped GCI | a fact in the human run only |

**Promotion** runs the other way: a bound derived in model 2 becomes a candidate GCI in
model 1, for review.

### Where the proof of concept sits: halfway

The PoC was built during the move. Its semantics are model 2: windows, points, closure. Its
inputs are model 1, and it does the translation implicitly, inside its rules:

- **Every class becomes a window, countable or not.** It reads Uberon classes, 19,478
  subclass edges, and restrictions as edges. From 310 seed terms it builds 778 nodes, so
  "epithelium" gets a window.
- **Inheritance runs inside the reasoner.** Bounds are copied down subclass edges; 213
  classes receive inherited bounds. That is model 1 behaviour in a model 2 engine.
- **Countability is never applied.** `src/timing/individuate.tsv` is empty. So rules that
  depend on an individual being one per organism, such as the exact reading of
  transformations, never fire in real runs.

The known failures come from this halfway state:
- the inheritance trap ("floor plate starts during CS10" copied to the midbrain floor plate);
- windows for open types;
- withholding by matching descriptive strings that the translation itself generates.

Phase 1 finishes the move. The reasoner becomes pure model 2, and the translation becomes an
explicit step that can be tested.

---

## 1. Where the project has got to

The repo grew in stages, each building on the last:

1. a curated table of human stage bounds, published as taxon-scoped axioms for Uberon;
2. evidence checking: quotes verified against a staging reference, with provenance rules;
3. an OWL pipeline that makes those axioms inferentially useful in Uberon;
4. a timing reasoner over Uberon's relations, which found errors in Uberon and HsapDv;
5. applications of it: a Uberon conflict report, HDCA annotation checking, stage partonomies.

It now holds four things with different users and rates of change: a dataset, a curation
method, a publication pipeline, and a reasoner.

## 2. The shape: four repositories

```
          reasoner  <-- contract -->  curation framework
                                       ^            ^
                                       |            |
                             human atlas   Drosophila atlas
```

### Reasoner

- **What:** rules for relative timing among countable intervals, running in Soufflé.
- **Vocabulary:** temporal relations with fixed meanings, plus a default mapping from RO.
- **Knows nothing about** any ontology, taxon, or how facts were curated.
- **Gives back:** minimal conflicts, tightest derived bounds with their support, answers to
  presence, coexistence and order queries.
- **Holds:** rules, semantics document, default mapping, tests and oracle, Lean proofs.

### Curation framework

What every species atlas shares:
- **Schema** for claims: bounds, developmental relations, order claims, countability, and the
  containment tag on part_of edges.
- **Evidence standard:** verbatim quotes, checked against a local corpus by hooks.
- **Agent skills** for curation, with configurable sources and a verification rule for each.
- **Templating:** claims to class-level GCIs, and claims to intervals and facts for the
  reasoner.
- **The curation loop:** run the reasoner, turn conflicts and containment warnings into
  curation tasks, withhold by policy, rerun.

### Human atlas (this repository, renamed)

- **Scope:** human developmental anatomy and its timing, not only HDCA.
- **Holds:** the curated claims and evidence, the idealised atlas built from them, and the
  applications:
  - the Uberon conflict report;
  - the HDCA check;
  - the EHDAA2 comparison;
  - stage partonomies.

### Drosophila atlas

- **Scope:** the same for Drosophila, with FBbt and FBdv. To involve Clare Pilgrim, the FBbt
  and FBdv editor.
- **Runs in parallel, and blocks nothing.** It is the test that nothing human-specific hides in
  the reasoner or the framework.

### The class level

- **Kept as a publication target.** Uberon needs GCIs and scoped classes.
- **Never seen by the reasoner.** The caller expands classes to intervals before export.
- **Promotion from intervals back to classes is open.** The likely form: a bound derived on a
  one-per-organism interval becomes a GCI. For a group, only "starts no earlier than" and
  "ends no later than" carry down to every member.

## 3. Layout in this repo until the split

```
reasoner/            -> reasoner repository
  rules/  queries/  mapping/ro.tsv  tests/  proofs/
  CONTRACT.md  SEMANTICS.md
framework/           -> curation framework repository
  schema/            claim schema
  evidence/          quote checking and hooks
  skills/            curation agent skills
  templates/         to_gci, to_facts
  loop/              run, triage, withhold, rerun
atlas/               stays: the human atlas
  table/  evidence/  sources/
  applications/      uberon_qc, hdca, partonomy
docs/
```

Merging into `main` first and splitting later loses nothing: `git filter-repo` extracts a
directory together with its history.

---

## 4. Plan

C-numbers refer to the critique's plan.

**Order (revised 2026-12-21).** Split first, then change the semantics:

1. Phase 1 without 1.4, in this order: 1.3, 1.7, 1.5, 1.6, 1.8. Results do not change.
2. Phase 5, the split, against contract v0 (not frozen).
3. 1.4, in the framework, for the pilot's terms only.
4. Phases 2–4, in the split repositories.

The split needs to know *where* the translation happens (1.3), not *what* it does (1.4).
1.4 is a content decision, and after the split it belongs to the framework. Countability
needs settling only for the terms a pilot uses; mature structures, present from fetal life
on, are nearly all ONE or FIXED under any rule.

### Phase 1 — Draw the boundaries (in this repo)

This phase finishes the move from model 1 to model 2 in the reasoning path (see "Two models"
above). Results should not change. 1.4, which changes them by design, now follows the split.

| step | what | source |
|---|---|---|
| 1.1 | Contract v0.1 and semantics v0.1 | done (drafts) |
| 1.2 | **Keys that survive the translation.** Facts are generated from sources, so each is identified by its content, not a minted identifier: source, subject, relation, object (e.g. `Uberon\|UBERON:0000080\|BFO:0000050\|UBERON:0000163`). An expanded copy's key is the base fact's key plus the individual it was copied to. Display text, including curator, moves to a separate column, so editing it no longer breaks a withholding. A corrected curated row gets a new key, so an old withholding lapses and is reported as unmatched. No `id` column in `src/axioms.tsv` | C6 |
| 1.3 | **Move the translation out of the reasoner.** Inheritance and a node per class move from the rules into `framework/templates/to_facts`. In this step it reproduces exactly what the rules do now, so every output matches row for row. This step is about *where* the translation happens | done: `framework/templates/to_facts.py` |
| 1.4 | **After the split, for the pilot's terms.** **Make the translation faithful.** Only countable classes become individuals; groups are groups, with `member_of`; one-per-organism terms are marked. This step is about *what* the translation does, and it changes results. Reads `docs/countability/uberon-network.tsv` (schema: `schema/countability.schema.json`), a first pass over the network's 778 nodes, unreviewed; review only the terms the pilot uses. Deliver a change report: each conflict and bound that appears or disappears, with its cause | C4 |
| 1.5 | Export curated bounds from the table directly, ontology relations from the ontology. Remove the dependency on `merged-full.owl` at reasoning time | new |
| 1.6 | Map through `mapping/ro.tsv`, still with containment for part_of so results don't move | new |
| 1.7 | Move HDCA and EHDAA2 rules out of the reasoner into `atlas/applications/` | done: `atlas/applications/hdca/` |
| 1.8 | Reorganise directories as in §3. Reasoner tests run with no ontology present; framework code mentions no human-specific term | new |
| 1.9 | Report contradictions inside the stage frame. Today they are computed but not reported; FBdv's was found only with a separate query | new |

- **Done when:**
  - the ten known conflicts and the predicted bounds reproduce from contract-form inputs;
  - every fixture passes.

### Phase 2 — Fix the semantics

Results change in this phase, each for a stated reason.

| step | what | example of the effect | source |
|---|---|---|---|
| 2.1 | Half-open intervals: fix `ends_during` | arch artery 1 becomes certainly present during CS12 | C2 |
| 2.2 | Persistence and "present by": `present_throughout`, `ends_during_or_after`, `starts_during_or_before`, under local identifiers | "liver present at birth" makes every earlier liver sample certainly present | C3 |
| 2.3 | part_of between structures maps to `coexists_with`. The containment check reports violations as warnings. Edges can be tagged as containment | mesonephric duct at week 12 no longer flagged; "otic pit outlives otic placode" becomes a warning | C5 |
| 2.4 | Direct order claims, through the proposed exists-after relations | "septum secundum after septum primum" can be curated | new |
| 2.5 | `directly_develops_from` maps to `starts_within`; the precursor-ceasing subproperties map to the strict relations | budding edges no longer imply false conflicts | new |
| 2.6 | Allen view replaced by the `order` query | a run drops from about 14 s to about 2 s | C1 |

- **Delivers:** semantics v0.2, and a rerun of the PoC and HDCA checks with a change log.
- **Done when:**
  - each change has a fixture;
  - the Uberon conflict report is regenerated as errors and warnings.

### Phase 3 — Test the group reading

| step | what | source |
|---|---|---|
| 3.1 | Extend the oracle to groups with explicit members, and to stage frames that are not a single chain | C8 |
| 3.2 | A non-anatomical fixture, if one is to hand | new |

- **Done when:** the oracle and the group lemmas (L2) agree with the rules.

### Phase 4 — Close the curation loop, and standardise it

| step | what | source |
|---|---|---|
| 4.1 | Repair policy: rank each conflict's facts by evidence tier, withhold, rerun | C7 |
| 4.2 | Conflicts and containment warnings delivered to the curation agent as tasks | new |
| 4.3 | Standardise the claim and evidence schema, reviewed against dismech's conventions. Keep quote checking against a corpus, enforced by hooks | new |
| 4.4 | Configurable sources beyond the one staging reference, each with a verification rule | new |
| 4.5 | Curate countability (beyond the pilot's terms), order claims and containment tags as first-class rows | new |
| 4.6 | First targeted cycle: the 89 HDCA-relevant terms, with start and persistence bounds | HDCA plan |

- **Done when:**
  - at least one conflict has gone round the loop end to end;
  - the HDCA check's "possible" share has fallen measurably.

### Phase 5 — Split

| step | what |
|---|---|
| 5.1 | Tag contract v0, semantics v0.1 and schema v0; v1 is frozen after phases 2–4 |
| 5.2 | Extract `reasoner/` and `framework/` into their own repositories, with history |
| 5.3 | Rename this repository as the human atlas; it consumes both as pinned dependencies |
| 5.4 | Move the Drosophila atlas onto the released framework and reasoner |

- **Why now, not after phases 2–4 (revised 2026-12-21):** the boundary is the hard part, and
  phase 1 draws it. Phases 2–4 change what the sides exchange, so the contract stays at v0
  and the atlases pin versions until it is frozen. The Drosophila atlas shows what the
  framework must hold before v1.
- **Why before phase 6:** phase 6 is a rewrite and should happen against a frozen contract.

### Phase 6 — Scale, and build on it

| step | what | source |
|---|---|---|
| 6.1 | Replace all-pairs closure: loop detection for conflicts, per-point stage positions for bounds, pair queries on demand. The present rules stay as the reference implementation | C9 |
| 6.2 | Stage-specific partonomy as a supported application | C10 |
| 6.3 | Promotion: emit derived bounds as reviewable GCIs where §2 says it is sound | new |
| 6.4 | Run at EHDAA2 scale | new |

- **Done when:** the fast implementation matches the reference on every fixture and the real
  networks, and runs an EHDAA2-sized atlas in seconds.

## 5. Parallel tracks

### RO proposals

Drafts in [ro-proposals.md](ro-proposals.md). Local identifiers stand in until RO assigns real
ones, and the mapping changes when it does.

| step | what |
|---|---|
| R1 | Check RO's release and tracker for each proposed relation (done 2026-12-14) |
| R2 | Filed as RO #912; pull request to follow: existence relations (starts during or before, ends during or after, exists throughout) |
| R3 | Filed as RO #913; pull request to follow: loosen directly develops from; add the precursor-ceasing subproperties |
| R4 | Filed as RO #914; pull request to follow: order relations between structures (exists after, directly after, immediately after) |

### Drosophila atlas

| step | what |
|---|---|
| F0 | **Started 2026-12-14**, local repository `canonical-ontogeny-drosophila`. Mushroom body lineage pilot. Found: one contradiction in FBdv's frame; FBbt carries stage only through part_of to organism-at-stage classes, and reading those as containment conflicts with metamorphosis |
| F1 | Agree scope with Clare Pilgrim. Aim: lineages with every intermediate cell type: neuroblast, each GMC, each neuron and its sibling, and the structures they develop in. NB7-1 first (FBbt names all six GMCs); mushroom body as a group-level comparison |
| F2 | Hand-written fixture in contract form; run it on the reasoner as it stands |
| F3 | Curation using copies of the human tooling. Note every human-specific assumption; these define what moves into the framework |

### Lean proofs

Proofs cover the logic, not the Soufflé program; Soufflé has no Lean semantics. A checker
closes the gap between them. This is demanding work; plan to use the strongest available
model for it, and review the statements, not only the fact that they compile.

| step | what | when | why |
|---|---|---|---|
| L1 | **Core theorem:** facts in the fragment are inconsistent exactly when the point graph has a loop with a strict step; the closure gives the tightest relation between any two points | any time | justifies the conflict guarantee, and the loop detection in 6.1 |
| L2 | **Group lemmas:** what each relation with a group subject or object implies for the hull; which derived bounds carry back to members | after phase 2 | the reading in semantics §3 is the least tested part of the rules |
| L3 | **Certificate checker**, verified in Lean: confirms each reported conflict is a strict loop and each bound follows from its support | before phase 5 | makes every reported result sound whatever the Soufflé code does |
| L4 | Optional: a verified naive closure as the test oracle | with L3 | adds completeness checking, which certificates cannot give |

## 6. Where each critique step went

| critique step | phase |
|---|---|
| C1 Allen view on demand | 2.6 |
| C2 fix "ends during" | 2.1 |
| C3 persistence bound | 2.2 |
| C4 drop type nodes | 1.4 |
| C5 part_of as overlap, with warnings | 2.3 |
| C6 stable identifiers | 1.2 |
| C7 minimal, ranked repair | 4.1 (curation side) |
| C8 oracle for groups | 3.1, with L2 |
| C9 replace all-pairs closure | 6.1, justified by L1 |
| C10 partonomy query | 6.2 |

## 7. Decisions

### Made (2026-12-14)

1. Merge the PoC line into `main`; split later with history.
2. part_of between structures defaults to temporal coexistence, which is not RO's `overlaps`.
   Containment violations are warnings. Edges can be tagged as containment in future.
3. Four repositories: reasoner, curation framework, human atlas, Drosophila atlas.
4. Persistence and order relations: local identifiers now, RO pull requests as soon as
   possible.
5. A Drosophila atlas starts now, in its own repository, with Clare Pilgrim. It is not blocking.
6. Evidence standard: quotes checked against a corpus by hooks. The schema is to be
   standardised in the framework.
7. directly develops from: loosen the definition, and request subproperties for the case
   where the precursor ceases.
8. Lean track as in §5.
9. Names:
   - the reasoner is **Chronogeny**;
   - the curation framework is **canonical-ontogeny-development-kit** (CODK), named after the
     Ontology Development Kit;
   - the human and Drosophila atlases are **canonical-ontogeny-human** and
     **canonical-ontogeny-drosophila**. "Canonical" means idealised, as in the Foundational Model of
     Anatomy (FMA).

10. The Drosophila repository is hosted on the Cellular-Semantics organisation for now; it
    can move if Clare Pilgrim prefers.

### Made (2026-12-21)

11. Split before the semantics changes: phase 1 without 1.4, then phase 5, then 1.4 and
    phases 2–4 (§4).
12. One countability assessment per term: `uberon-network.tsv` for Uberon, `classification.tsv`
    for EHDAA2, both under `schema/countability.schema.json`. The Uberon table is unreviewed;
    terms are reviewed when a pilot needs them. Clare Pilgrim has agreed to the Drosophila
    pilot.

### Open

| decision | needed by |
|---|---|
| First Drosophila case: NB7-1 proposed, to confirm with Clare Pilgrim | F1 |
