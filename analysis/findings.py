"""E3: run the six findings questions (transform/analyses/f*.sql) and write their tables.

The questions were frozen on 22 Oct 2026 in docs/EVALUATION.md before any was run. dbt
compiles each analysis (filling in ref() and source()), then each runs on the warehouse.
Writes docs/FINDINGS.md: the tables only. What they mean is written in EVALUATION.md, E3.

Usage: python analysis/findings.py
"""

import datetime as dt
import subprocess
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
ANALYSES = ROOT / "transform" / "analyses"
COMPILED = ROOT / "transform" / "target" / "compiled" / "buyer_radar" / "analyses"
OUT = ROOT / "docs" / "FINDINGS.md"
DBT = ROOT / ".venv" / "Scripts" / "dbt.exe"


def markdown(columns, rows):
    """A result as a Markdown table, numbers and dates written plainly."""
    def cell(value):
        if value is None:
            return ""
        if isinstance(value, float):
            return f"{value:,.1f}" if value != int(value) else f"{int(value):,}"
        if isinstance(value, int) and not isinstance(value, bool):
            return f"{value:,}"
        return str(value).replace("|", r"\|")
    lines = ["| " + " | ".join(columns) + " |", "|" + "---|" * len(columns)]
    lines += ["| " + " | ".join(cell(v) for v in row) + " |" for row in rows]
    return "\n".join(lines)


def main():
    subprocess.run([str(DBT), "compile", "--project-dir", "transform", "--profiles-dir", "transform",
                    "--select", "path:analyses", "--quiet"], cwd=ROOT, check=True)
    con = duckdb.connect(str(ROOT / "transform" / "warehouse.duckdb"), read_only=True)
    parts = ["# E3: findings tables",
             "",
             f"Run on {dt.date.today():%d %b %Y} by `analysis/findings.py` from the SQL in `transform/analyses/`.",
             "Questions frozen on 22 Oct 2026 (`docs/EVALUATION.md`, E3). **AI buyers are AI-flagged, not confirmed:**",
             "about 4 in 10 were real on the sealed test, 18 of 20 at the top of a weekly list. Market figures are",
             "Singapore only. What the tables mean is written in `docs/EVALUATION.md`, E3.",
             ""]
    for sql in sorted(ANALYSES.glob("f*.sql")):
        # the question: the first comment paragraph, from "-- F" to the first empty comment line
        comments = sql.read_text(encoding="utf-8").splitlines()
        start = next(i for i, l in enumerate(comments) if l.startswith("-- F"))
        end = next(i for i in range(start, len(comments)) if comments[i].strip() in ("--", ""))
        question = " ".join(l.removeprefix("--").strip() for l in comments[start:end])
        result = con.sql((COMPILED / sql.name).read_text(encoding="utf-8"))
        rows = result.fetchall()
        parts += [f"## {sql.stem}", "", question, "",
                  markdown(result.columns, rows), ""]
        print(f"{sql.name}: {len(rows)} rows")
    OUT.write_text("\n".join(parts), encoding="utf-8", newline="\n")
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
