"""Countability tables (docs/countability/*.tsv) against schema/countability.schema.json."""

import csv
import json
from pathlib import Path

import jsonschema
import pytest

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads((ROOT / "schema" / "countability.schema.json").read_text())
TABLES = sorted((ROOT / "docs" / "countability").glob("*.tsv"))


def test_schema_is_valid():
    jsonschema.Draft202012Validator.check_schema(SCHEMA)


@pytest.mark.parametrize("table", TABLES, ids=[t.name for t in TABLES])
def test_table(table):
    with table.open(newline="") as f:
        reader = csv.DictReader(f, delimiter="\t")
        assert reader.fieldnames == SCHEMA["x-columns"], f"{table.name}: columns differ from schema"
        rows = list(reader)
    validator = jsonschema.Draft202012Validator(SCHEMA)
    errors = [f"{r.get('id')}: {e.message}" for r in rows for e in validator.iter_errors(r)]
    assert not errors, f"{table.name}: {len(errors)} invalid rows, e.g.\n  " + "\n  ".join(errors[:10])
    ids = [r["id"] for r in rows]
    dupes = sorted({i for i in ids if ids.count(i) > 1})
    assert not dupes, f"{table.name}: repeated ids {dupes[:10]}"
