"""Class-level timing facts -> facts about the nodes the reasoner reasons over.

    python3 framework/templates/to_facts.py [--macros "HDCA EHDAA2 ..."] FACTS OUT

Roadmap step 1.3: the translation that datalog/semantics.dl used to do in its
rules, done here instead, with the same result. The reasoner then reads facts
about nodes only: no subclass hierarchy to walk, no withholding to apply.

What it does, in order:
  1. Withholding: drop every input fact whose key is in withheld.tsv.
  2. EHDAA2 (with EHDAA2): import EHDAA2 bounds for HDCA-relevant Uberon terms.
  3. Nodes: the seeds, structures with a bound, HDCA tissues (with HDCA), and
     everything reachable from them by subClassOf or a structural relation.
  4. Inheritance: a bound or structural relation on a class holds of each node
     below it. The copy's key is the base key + " | inherited by " + node.
  5. Keys: every key a fact could have in any pass, whatever is withheld, for
     the reasoner's stale-withholding report.

Macros are those of datalog/timing.dl; this reads HDCA, EHDAA2,
EHDAA2_INTENDED and EHDAA2_STARTS_ONLY and ignores the rest.

Inputs (FACTS): bound.csv, edge.csv, stage_rel.csv, seed.csv, withheld.tsv;
with HDCA sample.csv; with EHDAA2 ehdaa2_bound.csv, uberon_ehdaa2.csv.
Every other file in FACTS is copied to OUT unchanged.

Outputs (OUT), read by datalog/semantics.dl:
  node.csv          x
  node_bound.csv    x, pred, stage, why, base     bounds on nodes, own and inherited
  node_rel.csv      x, rel, y, why, base          structural relations, own and inherited
  node_subclass.csv x, y, why                     asserted subClassOf from a node
  stage_rel.csv     a, rel, b, why                stage relations, withheld removed
  fact_key.csv      why, base                     every key any pass could make
  ehdaa2_imported.csv  uberon, ehdaa2             (with EHDAA2) what was imported
`base` is the asserted fact a row comes from: its own key unless inherited.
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
READ = {"bound.csv", "edge.csv", "stage_rel.csv", "withheld.tsv", "ehdaa2_bound.csv",
        "uberon_ehdaa2.csv"}
WRITTEN = {"node.csv", "node_bound.csv", "node_rel.csv", "node_subclass.csv", "stage_rel.csv",
           "fact_key.csv", "ehdaa2_imported.csv"}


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


class Ehdaa2:
    """EHDAA2 bounds imported for HDCA-relevant Uberon terms (was datalog/ehdaa2.dl).

    EHDAA2 writes RO:0002496 / RO:0002497 ("starts during or after" / "ends during
    or before") for the first and last stage a structure is present. By default
    they are read as written; with EHDAA2_INTENDED as starts during / ends during.
    EHDAA2_STARTS_ONLY imports start bounds only. Only one-to-one cross-references
    are used: a Uberon term with exactly one EHDAA2 xref, to an EHDAA2 class no
    other Uberon term claims.
    """

    def __init__(self, facts, macros, samples):
        self.bounds = read(facts / "ehdaa2_bound.csv")
        # Distinct pairs, as Datalog counts them: a repeated row is one xref.
        xrefs = set(read(facts / "uberon_ehdaa2.csv"))
        n_u, n_e = defaultdict(int), defaultdict(int)
        for u, e in xrefs:
            n_u[u] += 1
            n_e[e] += 1
        self.one_to_one = {(u, e) for u, e in xrefs if n_u[u] == 1 and n_e[e] == 1}
        self.pred = {"RO:0002496"} if "EHDAA2_STARTS_ONLY" in macros else {"RO:0002496", "RO:0002497"}
        intended = "EHDAA2_INTENDED" in macros
        self.reading = {"RO:0002496": "RO:0002488" if intended else "RO:0002496",
                        "RO:0002497": "RO:0002492" if intended else "RO:0002497"}
        self.samples = samples
        self.by_e = defaultdict(list)  # look up with .get: indexing would add keys
        for e, p, s in self.bounds:
            self.by_e[e].append((p, s))

    @staticmethod
    def key(e, p, s, u):
        return f"EHDAA2: {e} {p} {s} (as {u})"

    def relevant(self, edges):
        """HDCA-relevant terms: annotated tissues and their direct parts, and
        the precursors and wholes of those (transitively)."""
        _, struct, _ = graph(edges)
        parts = {x for x, r, y, _ in edges if r == PART_OF and y in self.samples}
        return reach(self.samples | parts, struct)

    def imports(self, edges):
        """(u, pred as read, stage, key) for each import over these edges."""
        rel = self.relevant(edges)
        return [(u, self.reading[p], s, self.key(e, p, s, u))
                for u, e in self.one_to_one if u in rel
                for p, s in self.by_e.get(e, ()) if p in self.pred]

    def imported(self, edges):
        rel = self.relevant(edges)
        has_bound = {e for e, _, _ in self.bounds}
        return [(u, e) for u, e in self.one_to_one if u in rel and e in has_bound]

    def all_keys(self):
        """Every key an import could have, HDCA-relevant or not."""
        return [self.key(e, p, s, u) for u, e in self.one_to_one
                for p, s in self.by_e.get(e, ()) if p in self.pred]


def translate(facts, out, macros=()):
    facts, out = Path(facts), Path(out)
    macros = set(macros)
    hdca = "HDCA" in macros
    if "EHDAA2" in macros and not hdca:
        raise ValueError("EHDAA2 needs HDCA: imports are limited to HDCA-relevant terms")

    bound_in = read(facts / "bound.csv")
    edge_in = read(facts / "edge.csv")
    stage_rel_in = read(facts / "stage_rel.csv")
    seeds = {r[0] for r in read(facts / "seed.csv")}
    withheld = {r[0] for r in read(facts / "withheld.tsv", "\t")}
    samples = {r[3] for r in read(facts / "sample.csv")} if hdca else set()
    ehdaa2 = Ehdaa2(facts, macros, samples) if "EHDAA2" in macros else None

    # 1. Withholding.
    bound = [r for r in bound_in if r[3] not in withheld]
    edge = [r for r in edge_in if r[3] not in withheld]
    stage_rel = [r for r in stage_rel_in if r[3] not in withheld]

    # 2. EHDAA2 imports, over the edges left after withholding.
    if ehdaa2:
        bound += [r for r in ehdaa2.imports(edge) if r[3] not in withheld]

    # 3. Nodes: forward from the seeds along subClassOf and structural relations.
    parents, _, either = graph(edge)
    nodes = reach(seeds | {r[0] for r in bound} | samples, either)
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
    # before withholding. With HDCA and EHDAA2, the tissues and the imports
    # (over the edges before withholding) count as inputs too.
    keys = [(w, w) for *_, w in bound_in + edge_in + stage_rel_in] + copies
    pre_bound = list(bound_in)
    if ehdaa2:
        keys += [(w, w) for w in ehdaa2.all_keys()]
        pre_bound += ehdaa2.imports(edge_in)
    pre_parents, _, pre_either = graph(edge_in)
    pre_nodes = reach(seeds | {r[0] for r in pre_bound} | samples, pre_either)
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
    if ehdaa2:
        write(out / "ehdaa2_imported.csv", ["uberon", "ehdaa2"], ehdaa2.imported(edge))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("facts", help="directory of class-level facts")
    ap.add_argument("out", help="directory to write node-level facts to")
    ap.add_argument("--macros", default="", help='Soufflé macros of the run, e.g. "HDCA EHDAA2"')
    a = ap.parse_args()
    translate(a.facts, a.out, a.macros.split())


if __name__ == "__main__":
    main()
