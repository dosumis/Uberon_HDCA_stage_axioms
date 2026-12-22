"""Fixtures for datalog/timing.dl (docs/timing-individuals.md §8).

Each directory under tests/timing/cases/ is one case:

    input/      fact files; any the case omits are supplied empty, except
                stage_rel.csv, which defaults to tests/timing/stages.csv
    expected/   NAME.csv         must equal the program's NAME.csv, as a set of rows
                NAME.subset.csv  must be contained in it
                NAME.tsv         likewise, for the program's .tsv outputs
    macros      optional, one Soufflé -M macro per line
    application optional, the name of an application under atlas/applications/
                whose translation and program to run instead of the reasoner's

This file runs framework/templates/to_facts.py and Soufflé, and compares rows. It draws no temporal conclusion of
its own -- that is the point of keeping the reasoning in Datalog.
"""

import csv
import importlib.util
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "framework" / "templates"))
from to_facts import translate  # noqa: E402


def application(name):
    """(translate, program) of atlas/applications/<name>/."""
    d = ROOT / "atlas" / "applications" / name
    spec = importlib.util.spec_from_file_location(f"{name}_to_facts", d / "to_facts.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.translate, d / "timing.dl"
PROGRAM = ROOT / "datalog" / "timing.dl"
TIMING = Path(__file__).resolve().parent / "timing"
CASES = sorted(p for p in (TIMING / "cases").iterdir() if p.is_dir())

# Header rows for every input relation the program reads.
INPUTS = {
    "bound.csv": "x,pred,stage,why\n",
    "edge.csv": "x,rel,y,why\n",
    "stage_rel.csv": "a,rel,b,why\n",
    "seed.csv": "x\n",
    "label.csv": "id,label\n",
    "fact_note.csv": "why,note\n",
    "individuate.tsv": "uberon_id\tuberon_label\tindividuate\tcurator\tdate\tnote\n",
    "withheld.tsv": "why\treason\tcurator\tdate\n",
    # Read only by the hdca application.
    "sample.csv": "library,donor,publication,tissue,stage\n",
    "countability.tsv": ("id\tlabel\tsource\tcategory\tn\tvariable\tsided\tconfidence"
                         "\tcurator\tbasis\tvotes\tnote\n"),
    # Read only by the hdca application, with EHDAA2.
    "ehdaa2_bound.csv": "e,pred,stage\n",
    "uberon_ehdaa2.csv": "uberon,ehdaa2\n",
}

pytestmark = pytest.mark.skipif(
    shutil.which("souffle") is None, reason="souffle not on PATH")


def run(facts: Path, out: Path, macros=(), app=None):
    """Translate a facts directory to node facts, run the program over them, and
    return the output directory. With app, the application's translation and
    program; otherwise the framework's and the reasoner's."""
    nodes_dir = out.with_name(out.name + "-nodes")
    if app:
        app_translate, program = application(app)
        nodes = app_translate(facts, nodes_dir, macros)
    else:
        nodes, program = translate(facts, nodes_dir), PROGRAM
    out.mkdir(parents=True, exist_ok=True)
    cmd = ["souffle", "-F", str(nodes), "-D", str(out)]
    if macros:  # Soufflé takes one -M, with the macros space-separated
        cmd += ["-M", " ".join(macros)]
    subprocess.run(cmd + [str(program)], check=True, capture_output=True, text=True)
    return out


def rows(path: Path):
    with path.open(newline="") as f:
        reader = csv.reader(f)
        next(reader, None)
        return {tuple(r) for r in reader if r}


def stage_facts(case: Path, facts: Path):
    facts.mkdir(parents=True)
    for name, header in INPUTS.items():
        given = case / "input" / name
        if given.exists():
            shutil.copy(given, facts / name)
        elif name == "stage_rel.csv":
            shutil.copy(TIMING / "stages.csv", facts / name)
        else:
            (facts / name).write_text(header)


@pytest.mark.parametrize("case", CASES, ids=[c.name for c in CASES])
def test_case(case, tmp_path):
    facts = tmp_path / "facts"
    stage_facts(case, facts)
    macros_file = case / "macros"
    macros = macros_file.read_text().split() if macros_file.exists() else []
    app_file = case / "application"
    app = app_file.read_text().strip() if app_file.exists() else None
    out = run(facts, tmp_path / "out", macros, app)

    expectations = sorted((case / "expected").iterdir())
    assert expectations, f"{case.name} has no expected output"
    for exp in expectations:
        if exp.name.endswith(".subset.csv"):
            actual = rows(out / exp.name.replace(".subset.csv", ".csv"))
            missing = rows(exp) - actual
            assert not missing, f"{exp.name}: missing {sorted(missing)}"
        else:
            actual, wanted = rows(out / exp.name), rows(exp)
            assert actual == wanted, (
                f"{exp.name}:\n  unexpected {sorted(actual - wanted)}"
                f"\n  missing    {sorted(wanted - actual)}")
