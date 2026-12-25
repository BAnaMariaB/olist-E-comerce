"""The BI tools must not contain business rules. These tests read their definitions; nothing has to run."""

import re
from pathlib import Path

import pytest
import yaml

from metabase.dashboards import DASHBOARDS
from metabase.inventory import REPORT, dax_measures, questions, report
from metabase.provision import FILTER_COLUMNS, needed_columns

ROOT = Path(__file__).resolve().parent.parent
MODELS = ROOT / "dbt" / "models"


@pytest.fixture(scope="module")
def mart_columns():
    """Every table.column promised by the contracts of the marts."""
    files = [yaml.safe_load(path.read_text(encoding="utf-8")) for path in (MODELS / "marts").glob("*.yml")]
    return {f"{model['name']}.{column['name']}" for file in files for model in file["models"] for column in model["columns"]}


def steps(formula):
    if formula[0] == "/":
        return ["/", *steps(formula[1]), *steps(formula[2])]
    return [formula[0]]


def test_metabase_only_sums_counts_averages_and_divides():
    for _, card in questions():
        for measure in card["measures"] or []:
            assert set(steps(measure["formula"])) <= {"sum", "count", "avg", "/"}, card["name"]


def test_metabase_filters_only_use_ready_made_flags():
    for _, card in questions():
        for test, column, value in card["where"]:
            name = column.split(">")[-1].split(".")[-1]
            assert test == "=" and value == 1 and name.startswith(("is_", "has_")), card["name"]


def test_dax_only_sums_counts_averages_and_divides():
    measures = dax_measures()
    assert len(measures) == 10
    for name, formula in measures.items():
        assert set(re.findall(r"[A-Z]+(?= ?\()", formula)) <= {"SUM", "COUNTROWS", "AVERAGE", "DIVIDE"}, name
        # Once functions and columns are taken out, no operator, number or text may be left.
        rest = re.sub(r"[A-Z]+(?=\()|\w+\[\w+\]|(?<=COUNTROWS\()\w+", "", formula)
        assert not re.sub(r"[(), ]", "", rest), name


def test_the_bi_tools_only_use_columns_that_the_marts_promise(mart_columns):
    dax = {f"{table}.{column}" for formula in dax_measures().values() for table, column in re.findall(r"(\w+)\[(\w+)\]", formula)}
    assert not (needed_columns() | dax) - mart_columns


def tables_of(page):
    tables = set()
    for card in page["cards"]:
        if "table" not in card:
            continue
        links = [*card["by"], *(column for _, column, _ in card["where"])]
        links += [FILTER_COLUMNS[name].get(card["table"], "") for name in page["filters"] if name not in card["ignores"]]
        tables |= {card["table"], *(link.split(">")[1].split(".")[0] for link in links if ">" in link)}
    return tables


def test_exposures_match_what_the_dashboards_read():
    exposures = yaml.safe_load((MODELS / "exposures.yml").read_text(encoding="utf-8"))["exposures"]
    declared = {e["label"]: {re.search(r"'(\w+)'", reference)[1] for reference in e["depends_on"]} for e in exposures}
    expected = {}
    for page in DASHBOARDS:
        label = page["name"].replace(" (synthetic data)", ", synthetic data")
        expected[f"{label} (Metabase)"] = tables_of(page)
    export = (ROOT / "powerbi" / "export.py").read_text(encoding="utf-8")
    expected["Executive overview (Power BI)"] = set(re.findall(r"\bmarts\.(\w+)", export))
    assert declared == expected


def test_the_inventory_is_up_to_date():
    assert REPORT.read_text(encoding="utf-8") == report(), "Run: uv run python -m metabase.inventory"
