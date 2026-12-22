"""Class-level timing facts -> facts about the nodes the reasoner reasons over.

    python3 framework/templates/to_facts.py FACTS OUT

Roadmap step 1.3: the translation that the reasoner's rules used to do, done
here instead, with the same result. The reasoner then reads facts about nodes
only: no subclass hierarchy to walk, no withholding to apply.

What it does, in order:
  1. Withholding: drop every input fact whose key is in withheld.tsv.
  2. Extra bounds from the caller's sources (see translate), over the edges
     left after withholding.
  3. Nodes: the seeds, structures with a bound, the caller's extra nodes, and
     everything reachable from them by subClassOf or a structural relation.
  4. Inheritance: a bound or structural relation on a class holds of each node
     below it. The copy's key is the base key + " | inherited by " + node.
  5. Keys: every key a fact could have in any pass, whatever is withheld, for
     the reasoner's stale-withholding report.

Inputs (FACTS): bound.csv, edge.csv, stage_rel.csv, seed.csv, withheld.tsv.
Every other file in FACTS is copied to OUT unchanged.

Outputs (OUT), read by datalog/semantics.dl:
  node.csv          x
  node_bound.csv    x, pred, stage, why, base     bounds on nodes, own and inherited
  node_rel.csv      x, rel, y, why, base          structural relations, own and inherited
  node_subclass.csv x, y, why                     asserted subClassOf from a node
  stage_rel.csv     a, rel, b, why                stage relations, withheld removed
  fact_key.csv      why, base                     every key any pass could make
`base` is the asserted fact a row comes from: its own key unless inherited.

An application adds to this through translate()'s arguments, not by editing it:
atlas/applications/hdca/to_facts.py is an example.
"""

import argparse
import csv
import shutil
from collections import defaultdict
from pathlib import Path

SUBCLASS = "rdfs:subClassOf"
PART_OF = "BFO:0000050"
# The relations that relate one structure's window to another's.
STRUCT_RELS = {
    "RO:0002202",  # develops from
    "RO:0002207",  # directly develops from
    "RO:0002494",  # transformation of
    "RO:0002495",  # immediate transformation of
    PART_OF,       # part of
}
READ = {"bound.csv", "edge.csv", "stage_rel.csv", "withheld.tsv"}
WRITTEN = {"node.csv", "node_bound.csv", "node_rel.csv", "node_subclass.csv", "stage_rel.csv",
           "fact_key.csv"}


def copy_key(w, m):
    """The key of the copy of fact w that inheritance gives node m."""
    return f"{w} | inherited by {m}"


class MissingInput(FileNotFoundError):
    """A fact file the run needs is not in the facts directory."""


def read(path, delimiter=","):
    """Rows of a fact file, header dropped, as Soufflé reads it: CSV with
    RFC 4180 quoting, TSV with none (a `"` in a TSV field is just a character)."""
    if not path.exists():
        raise MissingInput(f"{path}: fact file missing")
    quoting = csv.QUOTE_NONE if delimiter == "\t" else csv.QUOTE_MINIMAL
    with path.open(newline="") as f:
        reader = csv.reader(f, delimiter=delimiter, quoting=quoting)
        next(reader, None)
        return [tuple(r) for r in reader if r]


def write(path, header, rows, delimiter=","):
    with path.open("w", newline="") as f:
        w = csv.writer(f, delimiter=delimiter, lineterminator="\n")
        w.writerow(header)
        w.writerows(sorted(set(rows)))


def reach(start, edges):
    """Everything reachable from `start` along `edges` (x -> set of y), start included."""
    seen, todo = set(start), list(start)
    while todo:
        x = todo.pop()
        for y in edges.get(x, ()):
            if y not in seen:
                seen.add(y)
                todo.append(y)
    return seen


def ancestors(nodes, parents):
    """anc(m) for each m in nodes: classes reachable by one or more subClassOf steps."""
    return {m: reach(parents.get(m, ()), parents) for m in nodes}


def graph(edges):
    """Successors by subClassOf, by structural relation, and either."""
    parents, struct, either = defaultdict(set), defaultdict(set), defaultdict(set)
    for x, r, y, _ in edges:
        if r == SUBCLASS:
            parents[x].add(y)
            either[x].add(y)
        elif r in STRUCT_RELS:
            struct[x].add(y)
            either[x].add(y)
    return parents, struct, either


def translate(facts, out, extra_nodes=(), sources=()):
    """Translate FACTS into OUT; return OUT.

    extra_nodes: structures to reason over in addition to the seeds.
    sources: extra bound sources, each an object with
      bounds(edges)    -> [(x, pred, stage, key)]: its bounds, given the edges
                          (x, rel, y, key) in force. Called with the edges left
                          after withholding, and with all edges, for the keys
                          any pass could make. Bounds it gives are inherited
                          like any other.
      keys()           -> keys its facts could have in some pass, beyond those
                          of bounds(all edges), which are included anyway.
      write(out, edges)   optional: write reports to OUT, given the edges left
                          after withholding.
    """
    facts, out = Path(facts), Path(out)
    extra_nodes = set(extra_nodes)

    bound_in = read(facts / "bound.csv")
    edge_in = read(facts / "edge.csv")
    stage_rel_in = read(facts / "stage_rel.csv")
    seeds = {r[0] for r in read(facts / "seed.csv")}
    withheld = {r[0] for r in read(facts / "withheld.tsv", "\t")}

    # 1. Withholding.
    bound = [r for r in bound_in if r[3] not in withheld]
    edge = [r for r in edge_in if r[3] not in withheld]
    stage_rel = [r for r in stage_rel_in if r[3] not in withheld]

    # 2. The caller's sources, over the edges left after withholding.
    for src in sources:
        bound += [r for r in src.bounds(edge) if r[3] not in withheld]

    # 3. Nodes: forward from the seeds along subClassOf and structural relations.
    parents, _, either = graph(edge)
    nodes = reach(seeds | {r[0] for r in bound} | extra_nodes, either)
    anc = ancestors(nodes, parents)

    # 4. Inheritance.
    bounds_of, rels_of = defaultdict(list), defaultdict(list)
    for x, p, s, w in bound:
        bounds_of[x].append((p, s, w))
    for x, r, y, w in edge:
        if r in STRUCT_RELS:
            rels_of[x].append((r, y, w))

    node_bound = [(x, p, s, w, w) for x, p, s, w in bound if x in nodes]
    node_rel = [(x, r, y, w, w) for x in nodes for r, y, w in rels_of[x]]
    node_subclass = [(x, y, w) for x, r, y, w in edge if r == SUBCLASS and x in nodes]
    copies = []  # (key, base) of every copy made in this pass, withheld or not
    for m in nodes:
        for g in anc[m]:
            for p, s, w in bounds_of[g]:
                w2 = copy_key(w, m)
                copies.append((w2, w))
                if w2 not in withheld:
                    node_bound.append((m, p, s, w2, w))
            for r, y, w in rels_of[g]:
                w2 = copy_key(w, m)
                copies.append((w2, w))
                if w2 not in withheld:
                    node_rel.append((m, r, y, w2, w))

    # 5. Keys any pass could make: the inputs, and their copies over the inputs
    # before withholding. The extra nodes and the sources' bounds (over the
    # edges before withholding) count as inputs too.
    keys = [(w, w) for *_, w in bound_in + edge_in + stage_rel_in] + copies
    pre_bound = list(bound_in)
    for src in sources:
        src_bound = src.bounds(edge_in)
        keys += [(w, w) for w in src.keys()] + [(r[3], r[3]) for r in src_bound]
        pre_bound += src_bound
    pre_parents, _, pre_either = graph(edge_in)
    pre_nodes = reach(seeds | {r[0] for r in pre_bound} | extra_nodes, pre_either)
    pre_bounds_of, pre_rels_of = defaultdict(set), defaultdict(set)
    for x, _, _, w in pre_bound:
        pre_bounds_of[x].add(w)
    for x, r, _, w in edge_in:
        if r in STRUCT_RELS:
            pre_rels_of[x].add(w)
    for m, gs in ancestors(pre_nodes, pre_parents).items():
        for g in gs:
            keys += [(copy_key(w, m), w) for w in pre_bounds_of[g] | pre_rels_of[g]]

    out.mkdir(parents=True, exist_ok=True)
    for f in facts.iterdir():
        if f.is_file() and f.name not in READ | WRITTEN:
            shutil.copy(f, out / f.name)
    shutil.copy(facts / "withheld.tsv", out / "withheld.tsv")
    write(out / "node.csv", ["x"], [(x,) for x in nodes])
    write(out / "node_bound.csv", ["x", "pred", "stage", "why", "base"], node_bound)
    write(out / "node_rel.csv", ["x", "rel", "y", "why", "base"], node_rel)
    write(out / "node_subclass.csv", ["x", "y", "why"], node_subclass)
    write(out / "stage_rel.csv", ["a", "rel", "b", "why"], stage_rel)
    write(out / "fact_key.csv", ["why", "base"], keys)
    for src in sources:
        if hasattr(src, "write"):
            src.write(out, edge)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("facts", help="directory of class-level facts")
    ap.add_argument("out", help="directory to write node-level facts to")
    a = ap.parse_args()
    translate(a.facts, a.out)


if __name__ == "__main__":
    main()
