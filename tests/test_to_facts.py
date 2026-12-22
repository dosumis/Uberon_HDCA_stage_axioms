"""framework/templates/to_facts.py: what it must refuse, and how it reads its inputs.

What it computes is tested through the reasoner's outputs, in test_timing.py.
"""

import csv
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "framework" / "templates"))
from to_facts import MissingInput, translate  # noqa: E402
from test_timing import TIMING, stage_facts  # noqa: E402

U19 = TIMING / "cases" / "U19_ehdaa2_via_part_of_sample"


def rows(path):
    with path.open(newline="") as f:
        return list(csv.reader(f))[1:]


@pytest.fixture
def facts(tmp_path):
    """A complete facts directory (U19's)."""
    stage_facts(U19, tmp_path / "facts")
    return tmp_path / "facts"


@pytest.mark.parametrize("name", ["bound.csv", "edge.csv", "stage_rel.csv", "seed.csv",
                                  "withheld.tsv"])
def test_missing_input_is_an_error(facts, tmp_path, name):
    (facts / name).unlink()
    with pytest.raises(MissingInput, match=name):
        translate(facts, tmp_path / "out")


def test_withheld_tsv_is_read_without_quoting(facts, tmp_path):
    """As Soufflé reads it: an unclosed quote in a reason must not swallow the
    rows after it, or their axioms come back into the run."""
    (facts / "bound.csv").write_text("x,pred,stage,why\nA,RO:0002488,CS10,a\nB,RO:0002488,CS10,b\n")
    (facts / "withheld.tsv").write_text(
        'why\treason\tcurator\tdate\n'
        'a\t"Presumably meant CS04\tt\t-\n'
        'b\tsecond row\tt\t-\n')
    out = translate(facts, tmp_path / "out")
    assert rows(out / "node_bound.csv") == []


class Source:
    """A bound source as an application supplies one (see translate)."""
    def bounds(self, edges):
        return [("G", "RO:0002488", "CS10", "src: G")] if any(r[2] == "G" for r in edges) else []

    def keys(self):
        return ["src: unused"]


def test_source_bounds_are_inherited_and_keyed(facts, tmp_path):
    (facts / "edge.csv").write_text("x,rel,y,why\nM,rdfs:subClassOf,G,M sub G\n")
    (facts / "seed.csv").write_text("x\nM\n")
    out = translate(facts, tmp_path / "out", extra_nodes={"T"}, sources=[Source()])
    assert ["M", "RO:0002488", "CS10", "src: G | inherited by M", "src: G"] in rows(out / "node_bound.csv")
    assert ["T"] in rows(out / "node.csv")
    keys = {r[0] for r in rows(out / "fact_key.csv")}
    assert {"src: G", "src: G | inherited by M", "src: unused"} <= keys
