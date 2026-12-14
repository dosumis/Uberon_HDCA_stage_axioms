# What to do when the stage ontology contradicts itself

**Repository:** this one (internal design ticket, not for Uberon)
**Status:** open. F is decided and built. Where to cut the loop is still
open; until that is decided, option A runs as a stopgap
**Related:** roadmap step 1.9; review of commit `c77315a`; FBdv issue #114

## In one paragraph

The timing reasoner places every structure inside a framework of developmental
stages taken from a stage ontology: HsapDv for human, FBdv for fly. If that
framework is itself contradictory, the reasoner's results cannot be trusted.
Until December 2026 it also blamed the wrong things, withholding correct
Uberon bounds for a mistake in the stage ontology. We now detect the
contradiction and, as a stopgap, withhold every stage relation on the
contradictory loop. That stops the wrong blame, but it removes correct stage
relations too: on HsapDv it shifts about 40 bounds and hides one real conflict.
This ticket explains the problem from scratch and sets out the options for
handling it properly.

---

## Background, for anyone new to the code

### Points and constraints

The reasoner (`datalog/`, run by Soufflé) does not work with stages or
structures directly. It works with **time points**:

- every stage S has a start point `start(S)` and an end point `end(S)`;
- every structure X has `start(X)` (when it comes into existence) and `end(X)`.

Each axiom is translated into **constraints** between points, either `a <= b`
or `a < b`. The translation lives in `datalog/semantics.dl`, one rule per kind
of axiom. The stage relations are:

| stage relation | constraint(s) |
|---|---|
| every stage S | `start(S) < end(S)` (generated automatically, named "stage S") |
| A immediately_preceded_by B | `end(B) = start(A)`, i.e. `<=` both ways |
| A preceded_by B | `end(B) <= start(A)` |
| A part_of B | `start(B) <= start(A)` and `end(A) <= end(B)` |

Each constraint remembers the axiom it came from (its `why`), so that any
problem can be reported against something a curator wrote.

### The frame

The **frame** is the set of constraints that join two stage points: the stage
ontology's own picture of the order of stages. Everything else is pinned to
it. "X starts during CS10" becomes `start(CS10) <= start(X) < end(CS10)`, and
bounds are then read off by following chains of constraints through the frame.

### Contradictions are strict loops

A set of `<=`/`<` constraints is contradictory exactly when you can follow
constraints from some point back to itself with at least one `<` on the way.
That would say `p < p`. We call this a **strict loop**. `network.dl` computes
every chain of constraints (the "closure") and looks for points strictly
before themselves.

The code distinguishes three kinds of loop:

- **inside the frame:** only stage points; the stage ontology is wrong on its
  own (`fbad`, `frame_cycle_edge`);
- **inside the structural graph:** only structure points, e.g. X develops from
  Y and Y develops from X (`xbad`, `cycle_edge`);
- **excursions:** a structure's lower bound, a chain through other structures,
  its upper bound, and back through the frame; two bounds that can't both hold
  (`excursion`).

### The pass loop

`make timing` runs the reasoner repeatedly. Each pass writes `withhold_next.tsv`,
listing every asserted axiom involved in a conflict it found. The next pass
runs with those axioms removed, as if they had been added to
`src/timing/withheld.tsv`. This repeats until a pass finds nothing. The bounds
in `build/timing/out` come from that last, consistent pass, and pass 1's
conflicts are the conflict report.

So "withholding" means "leave this axiom out and compute without it". It is
how a run gets from contradictory input to usable bounds. The cost is that
everything a withheld axiom would have contributed is lost.

---

## The problem

### 1. A broken frame made the pass loop blame structures (fixed)

If the frame has a strict loop, every stage point on it is "before itself", and
so before every other point on the loop. Any structure whose lower bound sits
on one of those stages and whose upper bound sits on another then looks like an
excursion: its two bounds seem incompatible. The bounds themselves are fine.

Before the fix, those structures' bounds went into `withhold_next.tsv` and the
stage relations at fault never did. Each pass removed correct Uberon bounds and
never touched the actual error. Fixture `U13_frame_contradiction_spares_bounds`
reproduces this with one structure ("X exists during C2"). The old rules
withheld `X during C2` and nothing else.

**Fix (in place):** excursions are looked for only against the part of the
frame off the loop (option F, below), so a broken frame can no longer make
a structure look conflicted. The frame's own loop is reported on its own, and
its asserted stage relations go into `culprit`, so the next pass withholds
them.

### 2. "On a loop" is not the same as "at fault"

This is the real open question.

A stage relation is reported if it lies on *some* strict loop. Loops may
revisit points (they are closed walks, not simple cycles), so once one strict
loop exists, every constraint inside the same tightly connected cluster of
stages is on one. (The cluster is the strongly connected component: every
point in it can reach every other point.) A single bad axiom therefore drags
in all its neighbours.

HsapDv is the worked example. `withheld.tsv` records the one wrong axiom:

> CS05a is asserted part_of CS05 and also immediately_preceded_by CS05; a part
> cannot start when its whole ends. Presumably meant CS04.

With that manual entry removed, pass 1 reports **14** stage relations:

| relation | |
|---|---|
| CS05a immediately_preceded_by CS05 | the actual error |
| CS05a part_of CS05 | correct |
| CS05b immediately_preceded_by CS05a | correct |
| CS05c immediately_preceded_by CS05b | correct |
| CS06a immediately_preceded_by CS05c | correct |
| CS06 immediately_preceded_by CS05c | correct |
| CS06a immediately_preceded_by CS05 | correct |
| CS06 immediately_preceded_by CS05 | correct |
| gastrula preceded_by blastula | correct |
| CS05b, CS05c part_of CS05 | correct |
| CS05 part_of blastula | correct |
| CS06 part_of gastrula | correct |
| CS06a part_of CS06 | correct |

(The "correct" column is a judgement from reading the relations, not something
the code knows.) The code cannot tell which of the 14 is wrong. Removing the
first alone is known to be enough (that is what the manual entry does), and
others may well be too. Choosing between them is a question about
developmental biology, not about logic.

### 3. Withholding all of them costs results

Comparing two full HsapDv runs with the current rules (option F built):

| | manual: withhold only CS05a ipb CS05 | automatic: withhold all 14 |
|---|---|---|
| passes | 2 | 2 |
| bound conflicts found | 33 | **32** |
| new lower bounds | 395 | 396 |
| new upper bounds | 351 | 344 |
| lower-bound rows that differ | 3 one way, 3 the other | |
| upper-bound rows that differ | 25 one way, 16 the other | |

The missing conflict is in this project's own axioms:

> amnion *starts during* CS05 versus lateral plate mesoderm *starts during*
> CS08, via amnion develops_from amniotic fold develops_from somatopleure,
> which is part_of lateral plate mesoderm.

With the CS05 stage relations removed, the frame no longer orders CS05 against
CS08 tightly enough to show the contradiction. So the automatic route doesn't
only loosen bounds. It **hides a real problem**, and the bounds it reports for
the stages involved are less tight than they should be.

To reproduce: copy `build/timing/facts` somewhere, drop the CS05a line from
its `withheld.tsv`, `touch` the copies, and run
`make timing FACTS=<copy> TIMING=<out dir>`.

### 4. Bounds computed in a pass with a broken frame

Within a pass where the frame is broken, `lower_bound.csv` and `upper_bound.csv`
are still written from the broken closure, and they are meaningless. This is
harmless as long as nobody reads intermediate passes: a broken frame always
leaves something in `withhold_next.tsv`, so the final `out/` pass always has a
consistent frame. But anyone opening `pass1/` should know this.

---

## Options

### A. Withhold every asserted relation on the loop (current, interim)

- **For:** fully automatic; consistent with how structure conflicts are
  already handled; never blames Uberon for a stage-ontology error; a run
  always finishes.
- **Against:** problem 2 and problem 3 above. It throws away correct stage
  relations, hides real conflicts and loosens bounds, and nothing in the final
  output says so except the per-pass warning in the console.

### B. Stop the run

When pass 1 finds a frame contradiction, print it and exit with an error,
asking a curator to add the wrong relation to `src/timing/withheld.tsv` with a
reason (as was done for CS05a).

- **For:** the person who chooses is someone who knows the biology; the
  result is the tightest one available; the decision is recorded with a
  reason, and the entry doubles as the report to send to the stage ontology.
- **Against:** a run can't finish unattended; a new stage-ontology release
  can break a pipeline that previously worked.

### C. Stop by default, with a flag to allow A

As B, but `make timing FRAME=withhold` (or similar) opts into A for
exploratory or unattended runs. The final output would record that the frame
was automatically pruned (for example a `frame_pruned.csv` in `out/`, or a line
in the summary).

- **For:** safe default, and an escape hatch for unattended runs.
- **Against:** two behaviours to test and document.

### D. Withhold as little as possible

Choose the smallest set of relations whose removal breaks every loop. In graph
terms this is a *minimum feedback arc set*. It is hard to compute in general
but trivial at the size of a stage ontology.

- **For:** automatic and much less damaging. In the HsapDv case it would
  remove one relation, not 14.
- **Against:** there are usually several minimal sets, and choosing among them
  is arbitrary unless backed by a rule (see E). The reasoner would then quietly
  make a biological decision, and that decision would need to be shown. It
  would also be the first optimisation step in a reasoner that is otherwise
  plain closure (`docs/reasoner-contract.md` keeps it thin on purpose).

### E. Prefer some relation types over others

A rule such as "when a loop forces a choice, distrust `immediately_preceded_by`
before `part_of`", or "distrust the most recently added axiom". Could combine
with D.

- **For:** in CS05a the faulty relation was an `immediately_preceded_by`, and
  sequencing errors may well be the commoner kind.
- **Against:** one example (two, with FBdv) is no evidence for a general rule,
  and a wrong rule makes the wrong choice silently.

### F. Gate locally, not globally

The first fix let a frame loop anywhere suppress every excursion. The
alternative is to
ignore only excursions whose frame step touches the loop's cluster, and keep
looking for conflicts elsewhere in the same pass.

- **For:** pass 1's conflict report stays complete for everything not near
  the broken stages.
- **Against:** "touches the cluster" is subtle to get right (a frame path can
  pass through the cluster without starting or ending in it), and the pass
  loop still needs one of A–E for the loop itself. It is independent of the
  A–E choice.

**Decided and built (2026-12-14): F.** Finding independent problems in the same
pass is better than uncovering them one after another. The subtlety above
goes away if "away from the loop" is defined on the frame itself, not by
examining each path:

1. Take the points on the frame's strict loops (`fbad`).
2. Build a *clean frame* from only the frame constraints whose two ends are
   both off the loop, and close it. It cannot contain a strict loop, since
   any such loop would pass through a dropped point.
3. Look for excursions against the clean frame (`cstpt`, `cfpath`,
   `cfspath` in `network.dl`). This replaced a global gate that suppressed
   every excursion while the frame was broken.

- *Sound:* every conflict found uses only constraints off the loop, so it is
  real however the stage ontology gets fixed. The frame's fault is never
  blamed on a structure.
- *Complete for independent conflicts:* any conflict that does not need the
  broken stages is found in the same pass as the frame contradiction.
- *Interdependent conflicts depend on the cut.* Where the only ordering
  between two stages runs through the loop, that ordering is unavailable
  until the loop is cut. If the cut keeps it, the conflict appears in the
  next pass. The amnion conflict in problem 3 is one of these: it needs CS05
  ordered before CS08. Under option A it is **lost, not delayed**, because
  A withholds the correct relations that would have shown it. F does not fix
  problem 3. Only a better cut (B–E) does.
- Fewer passes: the frame's relations and the structure culprits are
  withheld together.

Results on HsapDv (CS05a withholding removed): pass 1 reports the 14 frame
relations *and* 32 bound conflicts, exactly the manual run's 33 minus the
amnion one, and the run is clean at pass 2 instead of pass 3.

Test: U13 has a second structure, Z, anchored on stages D and E away from the
loop. Its conflict appears in pass 1 next to the frame contradiction, and X,
anchored on the loop, is still not blamed.

## Suggested direction

C seems the best fit to this project's habits: decisions about what to leave
out already live in `withheld.tsv`, each with a reason and a curator. A frame
contradiction is rare and is a bug to report upstream, so making a person look
at it costs little. D with E could later become the automatic mode, if more
examples show which relations tend to be wrong. Either way, the final
output should say when the frame was pruned automatically.

## Open questions

1. Is the curator always available to choose, or do we need unattended runs
   (CI, scheduled rebuilds)? This decides B against C.
2. Should the console warning become a non-zero exit, even under A, so CI
   notices?
3. For FBdv (pilot in `canonical-ontogeny-drosophila`), what does option A
   remove for the embryonic cycle 3 error, and does that hide anything there
   too? Not yet run.
4. ~~Is it worth doing F now?~~ Done; see F.

## Other review points recorded here

From the review of `c77315a`. Both were left as they are, deliberately:

- **"Over-reporting non-strict edges in the same cluster" — not a bug.** The
  review suggested that edges which share a cluster with a strict loop, but
  are on no strict loop themselves, were being reported. Because loops may
  revisit points, there are no such edges: every edge in a cluster that
  contains a strict edge lies on some strict closed walk. The rule was
  rewritten in a simpler, equivalent form (`edge A <= B` is on a strict loop
  iff `B < A` is entailed; `A < B` iff `B <= A`). Problem 2 above is the real
  issue the review was circling: closed-walk membership is far wider than
  "at fault".
- **Duplicated loop logic.** `fbad`/`frame_cycle_edge` and `xbad`/`cycle_edge`
  do the same job for the frame and for the structural graph. A Soufflé `.comp`
  component could express it once. Not done in phase 1: it would touch the
  structural cycle code, whose outputs phase 1 has to reproduce unchanged.
  It is a reasonable clean-up for phase 2, and should be done alongside
  whichever of D/E/F is chosen, since those would change both copies.
