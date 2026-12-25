"""List every Metabase question and Power BI measure in docs/metric_inventory.md.

Run with: uv run python -m metabase.inventory
Reads metabase/dashboards.py and powerbi/measures.tmdl, so neither Metabase nor Power BI has to run.
tests/test_metrics.py checks the same definitions for hidden business rules.
"""

import re
from pathlib import Path

from metabase.dashboards import DASHBOARDS

ROOT = Path(__file__).resolve().parent.parent
REPORT = ROOT / "docs" / "metric_inventory.md"
MEASURES = ROOT / "powerbi" / "measures.tmdl"


def questions():
    """(page, card) for every chart, tile and table."""
    return [(page["name"], card) for page in DASHBOARDS for card in page["cards"] if "table" in card]


def dax_measures():
    """{measure: formula}"""
    return dict(re.findall(r"^\s*measure '(.+?)' = (.+)$", MEASURES.read_text(encoding="utf-8"), flags=re.MULTILINE))


def written(formula):
    if formula[0] == "/":
        return " / ".join(written(part) for part in formula[1:])
    return f"{formula[0]}({', '.join(formula[1:]) or '*'})"


def report():
    lines = [
        "# Every question and measure", "",
        "Written by `uv run python -m metabase.inventory`. An automatic test fails when this list is out of date, "
        "or when a question or measure contains a business rule.", "",
        "**What is allowed:** sum, count, average and divide columns of the marts, group by them, and keep rows where a ready-made 0/1 column equals 1. "
        "A status list, a date comparison or a threshold is not allowed: those are in the dbt models.", "",
        "## Metabase", "",
    ]
    page = None
    for name, card in questions():
        if name != page:
            page = name
            lines += ["", f"### {page}", "", "| Question | Table | Calculation | Grouped by | Only rows where |", "|---|---|---|---|---|"]
        calculation = "<br>".join(f"{m['label']}: `{written(m['formula'])}`" for m in card["measures"] or []) or "columns as they are"
        grouped = ", ".join(f"`{column}`" for column in card["by"]) if card["measures"] else ""
        kept = ", ".join(f"`{column}` {test} {value}" for test, column, value in card["where"])
        lines.append(f"| {card['name']} | `{card['table']}` | {calculation} | {grouped} | {kept} |")
    lines += ["", "`link>table.column` is a column of a linked table, and `:month` groups dates by month.", "",
              "## Power BI", "", "| Measure | DAX |", "|---|---|"]
    lines += [f"| {name} | `{formula}` |" for name, formula in dax_measures().items()]
    return "\n".join(lines).replace("## Metabase\n\n\n", "## Metabase\n\n") + "\n"


if __name__ == "__main__":
    REPORT.write_text(report(), encoding="utf-8")
    print(f"{len(questions())} questions and {len(dax_measures())} measures listed in {REPORT.relative_to(ROOT)}")
