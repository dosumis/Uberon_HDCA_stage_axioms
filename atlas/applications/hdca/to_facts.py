"""The HDCA application's translation: framework to_facts plus HDCA and EHDAA2.

    python3 atlas/applications/hdca/to_facts.py [--macros "EHDAA2 ..."] FACTS OUT

Run before atlas/applications/hdca/timing.dl, with the same macros. It adds to
the framework translation (framework/templates/to_facts.py):
  - the tissues annotated on HDCA samples (sample.csv) as nodes;
  - with EHDAA2, EHDAA2 stage bounds for HDCA-relevant Uberon terms
    (ehdaa2_bound.csv, uberon_ehdaa2.csv), keyed "EHDAA2: ...", and a report
    of what was imported (ehdaa2_imported.csv). EHDAA2_INTENDED and
    EHDAA2_STARTS_ONLY choose how its predicates are read.
Other macros are the reasoner's and are ignored here.
"""

import argparse
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "framework" / "templates"))
from to_facts import PART_OF, graph, reach, read, translate as base_translate, write  # noqa: E402


class Ehdaa2:
    """EHDAA2 bounds imported for HDCA-relevant Uberon terms: a bound source for
    framework to_facts.translate.

    EHDAA2 writes RO:0002496 / RO:0002497 ("starts during or after" / "ends during
    or before") for the first and last stage a structure is present. By default
    they are read as written; with EHDAA2_INTENDED as starts during / ends during.
    EHDAA2_STARTS_ONLY imports start bounds only. Only one-to-one cross-references
    are used: a Uberon term with exactly one EHDAA2 xref, to an EHDAA2 class no
    other Uberon term claims.
    """

    def __init__(self, facts, macros, samples):
        self.rows = read(facts / "ehdaa2_bound.csv")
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
        for e, p, s in self.rows:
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

    def bounds(self, edges):
        """(u, pred as read, stage, key) for each import over these edges."""
        rel = self.relevant(edges)
        return [(u, self.reading[p], s, self.key(e, p, s, u))
                for u, e in self.one_to_one if u in rel
                for p, s in self.by_e.get(e, ()) if p in self.pred]

    def write(self, out, edges):
        """ehdaa2_imported.csv: the cross-references imported over these edges."""
        rel = self.relevant(edges)
        has_bound = {e for e, _, _ in self.rows}
        write(out / "ehdaa2_imported.csv", ["uberon", "ehdaa2"],
              [(u, e) for u, e in self.one_to_one if u in rel and e in has_bound])

    def keys(self):
        """Every key an import could have, HDCA-relevant or not."""
        return [self.key(e, p, s, u) for u, e in self.one_to_one
                for p, s in self.by_e.get(e, ()) if p in self.pred]


def translate(facts, out, macros=()):
    """The framework translation, with HDCA tissues and, with EHDAA2, its bounds."""
    facts, macros = Path(facts), set(macros)
    samples = {r[3] for r in read(facts / "sample.csv")}
    sources = [Ehdaa2(facts, macros, samples)] if "EHDAA2" in macros else []
    return base_translate(facts, out, extra_nodes=samples, sources=sources)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("facts", help="directory of class-level facts")
    ap.add_argument("out", help="directory to write node-level facts to")
    ap.add_argument("--macros", default="", help='macros of the run, e.g. "EHDAA2 EHDAA2_INTENDED"')
    a = ap.parse_args()
    translate(a.facts, a.out, a.macros.split())


if __name__ == "__main__":
    main()
