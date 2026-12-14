# Reasoner semantics (draft v0.1)

**Status: draft. Relation names are provisional and will settle in phase 2 of the
[roadmap](roadmap.md).** This document belongs to the reasoner. Callers need it to choose a
mapping. The exchange format is in [reasoner-contract.md](reasoner-contract.md).

---

## 1. Model

- Every interval x has a start point s(x) and an end point e(x), with s(x) < e(x).
- An interval occupies [s, e): from its start up to, not including, its end.
- Every fact is a conjunction of comparisons (<, ≤, =) between points.
- Stages are intervals like any other. Their only special role is as the frame that bounds are
  reported against.

The reasoner's vocabulary is purely temporal. Development, parthood and continuants appear
only in the default mapping (§4), which is where the reasoner's tie to RO is visible and
replaceable.

## 2. Vocabulary

For a fact `x relation y`:

| relation | constraint | typical source |
|---|---|---|
| `starts_during` | s(y) ≤ s(x) < e(y) | RO:0002488 to a stage |
| `starts_during_or_after` | s(y) ≤ s(x) | RO:0002496 |
| `starts_during_or_before` | s(x) < e(y) | proposed to RO: "present by S" |
| `ends_during` | s(y) < e(x) ≤ e(y) | RO:0002492 |
| `ends_during_or_before` | e(x) ≤ e(y) | RO:0002497 |
| `ends_during_or_after` | s(y) < e(x) | proposed to RO: persistence |
| `present_throughout` | s(x) ≤ s(y), e(y) ≤ e(x) | proposed to RO: persistence |
| `contained_in` | s(y) ≤ s(x), e(x) ≤ e(y) | RO:0002491; part_of between occurrents; part_of edges tagged as containment |
| `coexists_with` | s(y) < e(x), s(x) < e(y) | part_of between continuants (default) |
| `starts_after_start_of` | s(y) < s(x) | develops_from; proposed exists_after |
| `starts_within` | s(y) < s(x) ≤ e(y) | directly_develops_from; proposed exists_directly_after |
| `starts_after_end_of` | e(y) ≤ s(x) | transformation_of; preceded_by |
| `starts_at_end_of` | e(y) = s(x) | immediate_transformation_of; immediately_preceded_by; proposed exists_immediately_after; proposed directly develops from and replaces |
| `member_of` | as `contained_in`; y must be a group | caller's expansion of subclass edges among countable terms |

**`coexists_with` is temporal overlap only.** The two exist together at some time. It is not
RO's `overlaps` (RO:0002131), which is about sharing a part.

`starts_during` and `starts_within` differ only at the ends:
- **`starts_during`** includes y's start and excludes its end, the convention for stages.
- **`starts_within`** excludes y's start, since a precursor must already exist, and includes
  its end, since a structure may form at the moment its precursor ends.

## 3. Groups

Proposed reading. It is checked against the current rules in phase 3 and is a target for the
Lean group lemmas.

- A group's interval is the hull of its members: it starts with the first member to start and
  ends with the last to end.
- **Group as object:** `x R y` means x stands in R to *some* member of y. *Example: "arch
  artery 3 transformation_of pharyngeal arch arteries" says it transforms from one of them,
  not from all.* What follows for the hull is weaker. In this case it is s(y) < s(x), not
  e(y) ≤ s(x).
- **Group as subject:** `x R y` means *every* member of x stands in R to y. The reasoner
  derives the consequences for the hull that this entails.

## 4. Default mapping from RO

Shipped with the reasoner as `mapping/ro.tsv`. The caller can override any row.

| source relation | subject, object | maps to | alternative |
|---|---|---|---|
| BFO:0000050 part_of | continuant, continuant | `coexists_with` | `contained_in` for edges the caller tags as containment |
| BFO:0000050 part_of | occurrent, occurrent | `contained_in` | none |
| RO:0002202 develops_from | | `starts_after_start_of` | |
| RO:0002207 directly_develops_from | | `starts_within` | `starts_after_end_of`, RO's current text definition |
| RO:0002494 transformation_of | | `starts_after_end_of` | |
| RO:0002495 immediate_transformation_of | | `starts_at_end_of` | |
| BFO:0000062 preceded_by | | `starts_after_end_of` | |
| RO:0002087 immediately_preceded_by | | `starts_at_end_of` | |
| RO:0002488, 0002496, 0002492, 0002497 | to a stage | same-named relation | |
| RO:0002491 existence starts and ends during | to a stage | `contained_in` | |
| relations proposed in [ro-proposals.md](ro-proposals.md) | | as in §2 | |

Until the proposed relations have RO identifiers, the curation repo uses local identifiers and
maps those.

part_of between a continuant and an occurrent has no mapping and is an error in the caller's
export. Such a fact means participation, or existence during, not parthood.

**The containment check.** Because the default reading is weak, the curation side asks, for
every part_of edge, whether the reasoner entails that the part starts before or ends after its
whole. It reports each such edge as a warning, not a conflict. A curator who confirms that an
edge really is containment tags it, and from then on it maps to `contained_in`.

## 5. What the fragment cannot say

Completeness holds because every fact is a conjunction of point comparisons. These are
outside it:

- **Disjunctions:**
  - "x and y never coexist" means x ends before y starts *or* the reverse;
  - "x is before or after y" likewise.
- **Inequality:** s(x) ≠ s(y).
- **Durations and dates:** "lasts about two days", "at 28 days".

Adding any of these breaks the guarantee that a contradiction always shows up as a loop with
a strict step. That loop property is what makes the fast rewrite in phase 6 possible, so these
stay outside unless a case justifies the cost.

## 6. Open points

1. Whether a group may be a member of a group (cervical vertebrae within vertebrae).
2. Names: `starts_within` in particular.
3. **Member-wise relations between groups.** "Adult gamma Kenyon cells are immediate
   transformations of larval gamma Kenyon cells" is cell by cell. It is neither "some member"
   nor "every member" of §3. At the hull it gives only s(y) < s(x) and e(y) ≤ e(x), not
   e(y) = s(x), unless all members transform at once. This arose in the Drosophila mushroom
   body pilot.
4. **Stage carried by parthood.** FBbt expresses stage as part_of to organism-at-stage
   classes ("part of adult"). Such classes may need their own mapping: overlap by default,
   with an explicit window per class.
