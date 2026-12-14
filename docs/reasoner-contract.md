# Reasoner contract (draft v0.1)

**Status: draft for discussion. Nothing implements this yet.** It fixes what the timing
reasoner and its callers exchange once the two are separated ([roadmap.md](roadmap.md)). What
the relations *mean* is not part of this contract; that is the reasoner's own business, set out
in [reasoner-semantics.md](reasoner-semantics.md) and versioned separately.

The reasoner takes facts about intervals and returns what follows from them and what cannot
all be true. It knows no ontology, no taxon, and nothing about where a fact came from.

---

## 1. In

A run reads a directory of tab-separated files, each with a header row.

### `interval.tsv`

| column | meaning |
|---|---|
| `id` | opaque identifier, unique in the run |
| `kind` | `single`, `group` or `stage` |

- `single`: one countable thing, such as one structure in one idealised organism.
- `group`: a closed set of `single` or `group` members, declared with `member_of` facts.
- `stage`: an interval of the reference frame. Derived bounds are reported against stages.

### `fact.tsv`

| column | meaning |
|---|---|
| `fact` | opaque identifier, unique in the run |
| `subject`, `object` | interval identifiers |
| `relation` | a name from the semantics vocabulary |

To leave a fact out of a run, the caller doesn't export it.

### Query files (optional)

`presence.tsv` (interval, stage), `coexist.tsv` (x, y), `order.tsv` (x point, y point). See §2.

### Errors

The run fails, naming the offending row, when:
- a relation name is not in the vocabulary;
- a fact names an undeclared interval;
- the object of `member_of` is not a group.

## 2. Out

| file | one row per | columns |
|---|---|---|
| `manifest.json` | run | contract, semantics and reasoner versions; input and output counts |
| `conflict.tsv` | fact in a conflict | `conflict`, `fact` |
| `bound.tsv` | tightest bound on a point | `interval`, `point` (start, end), `relation` (after, at_or_after, before, at_or_before), `stage`, `stage_point` (start, end), `asserted` (yes/no), `support` (fact ids), `conflict` (id or empty) |
| `presence.tsv` | query row | adds `answer`: present_throughout, possible, absent |
| `coexist.tsv` | query row | adds `answer`: certainly, unknown, never |
| `order.tsv` | query row | adds `answer`: <, ≤, =, ≥, >, unknown |
| `warning.tsv` | warning | `kind`, `interval` (for example, a group with no members) |

- **A conflict** is a set of facts that cannot all hold, and that is minimal: drop any one fact
  and this contradiction goes. Every inconsistency is covered by at least one reported conflict.
  Withholding one fact from each conflict need not make the facts consistent, because other
  contradictions can remain. The caller reruns.
- **A bound** that depends on a contradiction carries that conflict's identifier and should
  not be trusted until the conflict is resolved.
- **Allen relations** are not output. Any pair's Allen relation follows from four `order`
  answers.

## 3. Guarantees

- **Sound:** every conflict is a real contradiction; every bound follows from its support.
- **Complete:** the reasoner reports a conflict whenever the facts are inconsistent. Each
  bound is the tightest that follows, and each query answer is the strongest that follows.
- **Deterministic:** the same inputs give the same outputs, conflict identifiers included.
- **Local:** a contradiction does not affect results for intervals whose bounds do not
  depend on it.

These hold only for the fragment the semantics document defines. Facts it cannot express are
outside the contract, not approximated.

## 4. What the caller does

- Decides what is an interval, and of which kind (countability).
- Expands class-level axioms to intervals, and applies any taxon filter.
- Maps its relations to the vocabulary. The reasoner ships a default mapping from RO; the
  caller may override it row by row.
- Keeps provenance, evidence tiers, labels and reasons for withholding, joined to results by
  fact identifier.
- Decides what to do about conflicts, and reruns.

## 5. Versions

The contract version changes when files or columns change. The semantics version changes when
the vocabulary changes:
- **minor:** a relation is added;
- **major:** a relation's constraints change.

The manifest records both.
