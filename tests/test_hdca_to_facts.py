"""atlas/applications/hdca/to_facts.py: the HDCA application's inputs.

What it computes is tested through fixtures with an `application` file, in
test_timing.py.
"""

import csv
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_timing import TIMING, application, stage_facts  # noqa: E402
from to_facts import MissingInput  # noqa: E402  (test_timing puts framework/templates on the path)

translate, _ = application("hdca")
U19 = TIMING / "cases" / "U19_ehdaa2_via_part_of_sample"


def rows(path):
    with path.open(newline="") as f:
        return list(csv.reader(f))[1:]


@pytest.fixture
def facts(tmp_path):
    """A complete facts directory, with HDCA and EHDAA2 inputs (U19's)."""
    stage_facts(U19, tmp_path / "facts")
    return tmp_path / "facts"


def test_samples_are_required(facts, tmp_path):
    (facts / "sample.csv").unlink()
    with pytest.raises(MissingInput, match="sample.csv"):
        translate(facts, tmp_path / "out")


@pytest.mark.parametrize("name", ["ehdaa2_bound.csv", "uberon_ehdaa2.csv"])
def test_ehdaa2_inputs_are_required_only_with_ehdaa2(facts, tmp_path, name):
    (facts / name).unlink()
    translate(facts, tmp_path / "plain")
    with pytest.raises(MissingInput, match=name):
        translate(facts, tmp_path / "out", ["EHDAA2"])


def test_repeated_xref_is_still_one_to_one(facts, tmp_path):
    """Datalog counted distinct pairs; a repeated row is the same cross-reference."""
    (facts / "uberon_ehdaa2.csv").write_text("uberon,ehdaa2\nQ,E\nQ,E\n")
    out = translate(facts, tmp_path / "out", ["EHDAA2"])
    assert rows(out / "ehdaa2_imported.csv") == [["Q", "E"]]
