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
    """A complete facts directory: U19's, which has HDCA and EHDAA2 inputs."""
    stage_facts(U19, tmp_path / "facts")
    return tmp_path / "facts"


@pytest.mark.parametrize("name", ["bound.csv", "edge.csv", "stage_rel.csv", "seed.csv",
                                  "withheld.tsv"])
def test_missing_input_is_an_error(facts, tmp_path, name):
    (facts / name).unlink()
    with pytest.raises(MissingInput, match=name):
        translate(facts, tmp_path / "out")


@pytest.mark.parametrize("name", ["ehdaa2_bound.csv", "uberon_ehdaa2.csv", "sample.csv"])
def test_missing_macro_input_is_an_error_only_under_its_macro(facts, tmp_path, name):
    (facts / name).unlink()
    translate(facts, tmp_path / "plain")
    with pytest.raises(MissingInput, match=name):
        translate(facts, tmp_path / "out", ["HDCA", "EHDAA2"])


def test_ehdaa2_needs_hdca(facts, tmp_path):
    with pytest.raises(ValueError, match="EHDAA2 needs HDCA"):
        translate(facts, tmp_path / "out", ["EHDAA2"])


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


def test_repeated_xref_is_still_one_to_one(facts, tmp_path):
    """Datalog counted distinct pairs; a repeated row is the same cross-reference."""
    (facts / "uberon_ehdaa2.csv").write_text("uberon,ehdaa2\nQ,E\nQ,E\n")
    out = translate(facts, tmp_path / "out", ["HDCA", "EHDAA2"])
    assert rows(out / "ehdaa2_imported.csv") == [["Q", "E"]]
