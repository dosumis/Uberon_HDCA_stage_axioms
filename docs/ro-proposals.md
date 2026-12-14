# Relations to propose to RO

**Status: drafts for review before filing, 2026-12-14.** Each proposal gives:
- a label (provisional, to agree with RO's editors);
- a text definition;
- the timing it implies, with s and e as start and end of existence;
- where it sits in RO's hierarchy;
- an example.

Until each has an RO identifier, the curation repo uses a local identifier and the reasoner
maps that (see [reasoner-semantics.md](reasoner-semantics.md) §4).

**Before filing, check RO's current release** for existing relations with the same meaning,
especially for A1.

---

## A. Existence relative to a stage or process

RO has "existence starts during or after" (RO:0002496) and "existence ends during or before"
(RO:0002497). It has neither of their mirror images, nor "exists throughout". Without them,
nothing can say that a structure is *already* present or *still* present at a stage. In the
HDCA check that leaves most samples at "possible": nothing says the liver still exists after
CS16.

### A1. existence starts during or before

- **Definition:** x existence starts during or before y if and only if the time point at which
  x starts is before or equal to the time point at which y ends.
- **Timing:** s(x) < e(y), taking y's end as excluded.
- **Example:** liver existence starts during or before Carnegie stage 16.
- **Use:** an upper bound on a start, without claiming which stage it falls in. HDCA needs
  this for precursors: the thymus primordium has formed by stage S.

### A2. existence ends during or after

- **Definition:** x existence ends during or after y if and only if the time point at which x
  ends is after the time point at which y starts.
- **Timing:** s(y) < e(x).
- **Example:** liver existence ends during or after Carnegie stage 23.
- **Use:** a persistence claim. The structure has not ended before the stage.

### A3. exists throughout

- **Definition:** x exists throughout y if and only if x starts before or at the start of y,
  and ends at or after the end of y.
- **Timing:** s(x) ≤ s(y), e(y) ≤ e(x).
- **Hierarchy:** a subproperty of both A1 and A2.
- **Example:** heart exists throughout Carnegie stage 20.

## B. Order between two structures (continuant to continuant)

These let a curator state that one structure appears after another, where no developmental
relation holds or none is known. Earlier drafts put them in Uberon's `uberon/core#` namespace
([timing-individuals.md](timing-individuals.md)); RO is the better home.

### B1. exists after

- **Definition:** x exists after y if and only if x starts existing after y starts existing.
- **Timing:** s(y) < s(x).
- **Example:** septum secundum exists after septum primum.
- **Note:** develops_from implies it. Whether RO should assert develops_from ⊑ exists after is
  a separate question: it commits RO to "a precursor starts first".

### B2. exists directly after

- **Definition:** x exists directly after y if and only if x starts after y starts, and no
  later than y ends.
- **Timing:** s(y) < s(x) ≤ e(y).
- **Hierarchy:** subproperty of B1.

### B3. exists immediately after

- **Definition:** x exists immediately after y if and only if x starts exactly when y ends.
- **Timing:** e(y) = s(x).
- **Hierarchy:** subproperty of B2.

## C. directly develops from

### C0. Request: loosen the text definition of directly develops from (RO:0002207)

- **Current reading of the text:** the precursor ends before or when the product starts.
- **Problem:** many uses in Uberon describe budding, where the precursor carries on. *Example:
  the lung bud develops from the foregut endoderm, which continues.* Read strictly, these
  edges imply false contradictions.
- **Request:** allow the precursor to continue. Timing: s(y) < s(x) ≤ e(y). The product starts
  while the precursor exists, or at the moment it ends.

### C1. directly develops from, precursor ceasing

- **Label:** provisional. "directly develops from and replaces" is one candidate.
- **Definition:** x directly develops from y, and y ceases to exist when or before x starts.
- **Timing:** e(y) ≤ s(x).
- **Hierarchy:** subproperty of directly develops from. Transformation of (RO:0002494) would
  fit beneath it. Transformation adds that x and y are the same material entity, which this
  relation does not require.
- **Example:** femur directly develops from femur cartilage element, which is replaced as the
  bone forms.

### C2. directly develops from, precursor ceasing immediately

- **Definition:** as C1, and y ceases exactly when x starts.
- **Timing:** e(y) = s(x).
- **Hierarchy:** subproperty of C1. Immediate transformation of (RO:0002495) fits beneath it.

---

## Filing plan

1. Search RO's issue tracker and current release for each relation.
2. **Issue 1:** A1–A3, the existence relations, as one pull request. They are independent of
   the rest.
3. **Issue 2:** C0 together with C1–C2. Loosening the definition and adding subproperties for
   the strict case go together, so existing strict uses have somewhere to move.
4. **Issue 3:** B1–B3, the order relations.
5. For each, add an example axiom from Uberon or this repo's table, and link the evidence row
   where there is one.
