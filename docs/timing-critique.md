# Critique of the timing reasoner, and a plan

A review of the Datalog system in `datalog/` (branch `timing-souffle-poc`, reviewed
2026-11-10): what it is for, where its logic holds and where it doesn't, how it scales, and
what to change. Each point has a worked example. Measurements are from this repo's two real
networks.

---

## 1. What the system is for

Three jobs, all for one taxon at a time:

- **Conflicts.** Find statements that cannot all be true. *Example: Uberon says the neural
  tube's marginal layer develops from its mantle layer; O'Rahilly records the marginal layer at
  CS12 and the mantle layer at CS13.*
- **Bounds.** Derive stage bounds nobody curated. *Example: pharyngeal arch artery 3 has no
  curated end, but it is part of arch 3, which ends by CS17.*
- **Queries.** Answer timing questions. *Example: could the heart tube and the atrial septum
  primum ever coexist? No: one ends in CS11, the other starts in CS13.*

It does all three the same way. Every structure gets a start point and an end point; so does
every stage. Every axiom becomes "this point is before, or not after, that point". The program
then works out every ordering that follows (the *closure*).

### A note on "class" and "individual"

The plan talks about an atlas of individuals. The implementation is not quite that, and the
difference matters for several points below. It has one node per **Uberon term**, and a term
can be one of three things:

| kind of term | example | what its node means | status |
|---|---|---|---|
| one structure per embryo | pharyngeal arch 3, liver | that structure's lifetime | a true individual |
| a countable group | "pharyngeal arch" (five of them), "somite" | from the first member's start to the last member's end | a group individual: sound, closed set of members |
| an open-ended type | "organ", "primordium", "multi-tissue structure" | a window over everything of that type | **not an individual at all**; machinery |

When this document says "class", it means the third kind, or the class-level axioms that are
copied down to subclasses when facts are generated. 21% of the PoC's nodes are of the third
kind. §3.4 proposes removing them.

---

## 2. Logic: what holds up

1. **The core is exact.** For constraints of the form "before" and "not after" between points,
   following every chain of orderings finds every conflict and every consequence. Nothing is
   approximated.
2. **The translation is auditable.** `semantics.dl` has one rule per relation and draws no
   conclusions. A biologist can check each rule against the semantics table without reading
   the reasoner.
3. **Stages are intervals in the same network.** No stage numbering is needed. *Example:
   HsapDv never says CS23 is followed by week 9, but the order is still derived: CS23 lies in
   the embryonic stage, which immediately precedes the fetal stage, which contains week 9.*
4. **Stage granularity is respected.** *Example: the optic vesicle ends during CS13 and the
   optic cup starts during CS13. The system answers "unknown" to whether they coexist, which is
   the honest answer from stage-level data.*
5. **It is tested against an independent solver**, on 180 random small networks.

---

## 3. Logic: weaknesses

### 3.1 Repairing conflicts throws away too much

After the first pass, every axiom that appears in any conflict explanation is withheld, and the
bounds are recomputed from the rest.

*Example.* The marginal-layer conflict involves three statements: two sourced stage bounds and
one Uberon `develops_from` edge. Only one of them needs to go, almost certainly the edge. The
system removes all three, plus every copy inherited by subclasses. Across the PoC that is 91
axioms withheld for 10 conflicts. Structures in those families then get weaker bounds than the
evidence supports: the neural tube loses its sourced CS10 start, so "do the neural fold and
neural tube coexist?" comes back "unknown" when the data says "certainly".

**Plan:** compute the smallest sets of statements whose removal restores consistency, and rank
them by provenance: a quoted bound outranks an unsourced one, which outranks an imported
relation. Withhold only the lowest-ranked member of each set, and show the alternatives.

### 3.2 Explanations are guaranteed only for a simple stage frame

A conflict is explained as two bounds plus the path of relations joining them. That is provably
enough when stages form a single chain. HsapDv's stages are a partial order: Carnegie stages,
weeks, and LMP months are separate chains linked only by nesting.

*Example of what could go wrong.* Suppose one structure is bounded only against LMP months and
a related one only against weeks, and the conflict depends on how months and weeks interleave.
No single pair of bounds explains it. The program reports such cases as "unexplained" rather
than hiding them. None has occurred yet, but there is no method for them.

**Plan:** covered by the minimal-conflict-set computation in 3.1, which does not depend on the
frame's shape.

### 3.3 Most results rest on one reading of part_of

The system reads "X part_of Y" as "X exists only while Y exists". Remove that reading and
conflicts fall from 10 to 2 and derived bounds from 746 to 246.

*Example where it is right.* Arch artery 3 is part of arch 3. The arch ends by CS17, so the
artery, under that name, does too.

*Example where it is wrong.* The mesonephric duct is part of the mesonephros. The mesonephros
regresses at about CS20. The system concludes the duct is gone too, and flags HDCA's
mesonephric-duct samples at weeks 11–13 as impossible. But the duct persists in males and
becomes the vas deferens.

**Plan:** §4.

### 3.4 Open-ended types are treated as if they were structures

Every superclass of a curated term becomes a node with a start and an end, all the way up to
"anatomical structure".

*Example.* "What must already exist when the metanephros starts?" returns 269 answers. Many are
"organ", "anatomical system", "multicellular organism". These are true in a vacuous sense: the
first organ of any kind predates the metanephros. They say nothing, and they cost a fifth of
the network.

**Plan:** stop creating nodes for terms the countability assessment marks as types. Copy their
axioms down to their countable subclasses when facts are generated, which the system already
does, and drop the nodes themselves.

### 3.5 The window argument has not been tested

The claim that group terms can be treated as one window, and that every relation except the
two transformations stays sound, was argued on paper. The oracle does not test it: its random
networks have two or three single structures and no groups or subclasses.

*Example of the claim.* "Every pharyngeal arch artery is part of some pharyngeal arch" is taken
to imply that the window of all arch arteries overlaps or lies within the window of all arches.
That is true. But the same step for "immediate transformation" fails unless the precursor is
one per embryo, and the code relies on a hand-derived table of which steps are safe.

**Plan:** extend the oracle to generate groups with explicit members and check the window
rules against the member-level truth.

### 3.6 "Ends during" is encoded inconsistently

*Example.* Arch artery 1 is curated as ending during CS12. The encoding lets it end at the very
instant CS12 begins, so "is arch artery 1 present during CS12?" comes back "possibly", not
"certainly".

**Plan:** treat a structure as existing from its start up to, but not including, its end, and
"ends during S" as: its last moment falls within S. Change the rule, the fixtures and the
oracle together. The ten known conflicts are unaffected; this was checked.

### 3.7 Nothing can say that an organ persists

Every bound type says when something starts or ends. None says "still there at stage S".

*Example.* The liver starts by CS12 and never ends. HDCA has liver samples at CS16. The system
can only say the liver is "possibly" present at CS16, because nothing rules out its having
ended at CS13. About 80% of HDCA's embryonic annotations are "possible" for this reason.

**Plan:** add one bound type, "ends during or after S" (equivalently, "present at S"), as a
local addition to the semantics table. RO has no such relation. A single row "liver: present
at birth" would then make every earlier liver sample "certainly present".

### 3.8 An axiom's identity is a string

Withholding works by matching the text that describes an axiom. Inherited copies get a new
string each: "X starts during CS12 | inherited by Y".

*Example.* `src/timing/withheld.tsv` withholds the faulty HsapDv edge by the exact text
"HsapDv: HsapDv:0000031 RO:0002087 HsapDv:0000009". If the export query ever formats that text
differently, the entry silently matches nothing, the edge comes back, and the stage frame is
inconsistent again with no warning that a withheld entry went unused.

**Plan:** give every source axiom an identifier at export; let inherited copies carry the same
identifier plus the inheriting term; and report any withheld entry that matches nothing.

---

## 4. The part_of reading: a plan

Three readings are available.

| reading | what it claims | effect |
|---|---|---|
| **containment** (current) | the part exists only while the whole does | strong; wrong for parts that outlive their whole |
| **whenever both exist** | at any time both exist, one is part of the other | says nothing about timing by itself |
| **whenever both exist, and they do coexist** | as above, plus their lifetimes overlap | weak but safe |

**Plan:**

1. Use the third reading as the constraint. A part and whole that can never coexist is then an
   error under any reading. *Hypothetical example: "X part_of Y" where X is curated as ending
   at CS12 and Y as starting at CS15. On current data no part_of edge fails this weak test;
   the two conflicts that survive it do not involve part_of.*
2. Test containment edge by edge and report failures as warnings, not errors. *Example: "otic
   pit outlives otic placode" is a warning that part_of is being used for a later phase of the
   same tissue.*
3. Keep bounds that depend on containment, labelled as conditional. *Example: "arch artery 3
   ends by CS17, assuming it does not outlive its arch".*
4. Use the "whenever both exist" reading for what it is good at: **stage-specific
   partonomies** (§5).

---

## 5. Stage-specific partonomies

Under "whenever both exist", a partonomy is not one fixed tree. At each stage it is the tree
restricted to what exists then. Given a structure and a stage, the system can list its parts as
present, possible or absent. A prototype is in
[`datalog/queries/partonomy.dl`](../datalog/queries/partonomy.dl).

*Example: the pharyngeal arch system, from current data.*

| stage | present | absent |
|---|---|---|
| CS10 | arches 1, 2; arch arteries 1, 2; pouches 1, 2 | arches 3, 4, 6; arch arteries 3, 4, 6; pouches 3, 4 |
| CS12 | arches 1, 2, 3, 4, 6; arch arteries 2, 4, 6; pouch 4 | none |
| CS18 | none | every arch; arch arteries 1, 2 |

This is the developing pharyngeal system read straight off Uberon plus the curated bounds. It
also shows four things the approach has to handle:

1. **Three answers, not two.** At CS12, arch artery 3 is only "possible": it has a start (CS11)
   but no curated end, so nothing says it lasted into CS12. Most parts are "possible" for the
   same reason. This is 3.7 again.
2. **Chains through a whole that no longer exists.** At CS18 the arches are gone, but arch
   arteries 3, 4 and 6 are still "possible". They reach the pharyngeal arch system only
   *through* their arch. Whether an artery is still part of the system once its arch has gone
   is a modelling choice. The prototype keeps such parts and marks them "through an absent
   whole". These are exactly the places where the adult partonomy differs: the artery is by
   then part of the arterial system.
3. **Parts that never exist in the taxon.** Arches 5, 7 and 8 appear as "possible". They are
   Uberon terms for other vertebrates. A human atlas needs the taxon filter applied to parts,
   not only to the seeds.
4. **Substituting precursors.** Where a part has not yet formed, its precursor often occupies
   its place. *Example: at CS17 the thymus is absent but the thymus primordium is present.* A
   stage partonomy could show the precursor in the part's position, which is what a
   stage-specific atlas such as EHDAA2 does by hand.

**Plan:** promote the prototype to a supported query once the persistence bound (3.7) and the
endpoint fix (3.6) are in, since both directly cut the number of "possible" answers. Add the
taxon filter and the precursor substitution as options.

---

## 6. Scaling

### 6.1 Measured

| network | structures | points | entailed orderings | time to compute them |
|---|---:|---:|---:|---:|
| PoC | 778 | 2,032 | 1.11 million | about 1.7 s |
| HDCA | 1,042 | 2,560 | 1.27 million | about 1.8 s |

- **The result is dense.** 19–27% of all pairs of points are ordered. This is inherent:
  development is close to a single timeline. *Example: the neural plate (CS8) is before the
  metanephros (CS14), although nothing relates them. Both are tied to stages, and stages are
  ordered. So the system stores that pair, and a million like it.*
- **The work is doubled.** "Strictly before" and "not after" are stored as two relations of
  almost the same size.
- **The computation of orderings is not where the time goes.** Of a 14-second pass, 12 seconds
  are spent on the Allen-relation view, a report of 7,800 rows that nothing else uses.

### 6.2 Expected

Storage and time grow with the square of the number of points.

| scope | points | orderings stored (estimate) | verdict |
|---|---:|---:|---|
| EHDAA2 (2,456 structures) | about 5,500 | 6–8 million, twice | fine: seconds to tens of seconds |
| all human-relevant Uberon (about 15,000) | about 30,000 | 200–250 million, twice | borderline: tens of GB |

The estimates assume the measured density holds. Three things multiply the cost: every repair
pass repeats the whole computation; type nodes add points; and conflict explanation compares
bounds with bounds.

### 6.3 Why it need not be quadratic

The three jobs need much less than every pair.

- **Conflicts** need only to know whether a loop of orderings contains a strict step. That is a
  single walk over the network. *Example: marginal layer → before end of CS12 → start of CS13 →
  mantle layer → strictly before marginal layer. One loop, found without comparing the
  metanephros to the neural plate.*
- **Bounds** need only, for each point, its position against the stages. HsapDv's stages fall
  into a handful of chains (Carnegie stages, weeks, months, years). *Example: for "start of
  arch artery 3" store "at or after start of CS11; before end of CS11" and nothing else.* That
  is a few numbers per point.
- **Pair queries** are asked a few at a time. *Example: "do the heart tube and septum primum
  coexist?" needs four comparisons, computed when asked.*

---

## 7. Plan, in order

| # | change | why | effort |
|---|---|---|---|
| 1 | Make the Allen view on-demand | removes about 85% of run time | small |
| 2 | Fix "ends during" (3.6) | correctness; fewer "possible" answers | small |
| 3 | Add the persistence bound (3.7) | unlocks HDCA presence answers and partonomies | small |
| 4 | Drop type nodes (3.4) | a fifth of the network; removes noise from queries | small |
| 5 | Switch part_of to overlap, with containment warnings and conditional bounds (§4) | removes false positives; keeps the useful bounds, labelled | medium |
| 6 | Stable axiom identifiers (3.8) | needed by 7 | small |
| 7 | Minimal, provenance-ranked conflict repair (3.1, 3.2) | keeps evidence; one pass instead of several | medium |
| 8 | Extend the oracle to groups and subclasses (3.5) | tests the window argument | medium |
| 9 | Replace all-pairs with loop detection, per-point stage positions and on-demand pair queries (6.3) | linear growth; independent parts of the network can run separately and be updated when one row changes | large |
| 10 | Stage-specific partonomy as a supported query (§5) | a concrete product for HDCA | medium, after 2, 3, 5 |

Steps 1–4 are independent and small. Step 9 is the only large one. It should keep the present
all-pairs program as the reference: three obvious rules, slow, used in tests to check the fast
one, the way the brute-force oracle checks the present one.
