"""sql/의 질의를 실행해 reports/tables/*.csv, docs/index.html(리포트), docs/dashboard.html(대시보드)을 만든다."""

import csv
import json
import sqlite3
from pathlib import Path

import keywords

ROOT = Path(__file__).resolve().parent.parent


def run(db: Path) -> tuple[dict[str, list[dict]], dict]:
    con = sqlite3.connect(db)
    con.row_factory = sqlite3.Row
    out = {}
    for path in sorted((ROOT / "sql").glob("*.sql")):
        out[path.stem] = [dict(r) for r in con.execute(path.read_text(encoding="utf-8"))]
    con.row_factory = None
    out["words_summary"], out["words_yearly"] = keywords.count(con)
    cube = keywords.cube(con)
    con.close()
    return out, cube


def main() -> None:
    tables, cube = run(ROOT / "data/kbeauty.db")
    folder = ROOT / "reports/tables"
    folder.mkdir(parents=True, exist_ok=True)
    for name, rows in tables.items():
        with (folder / f"{name}.csv").open("w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
        print(f"{name}: {len(rows)}행")
    script = (ROOT / "scripts/chart.js").read_text(encoding="utf-8")
    pages = {"index": tables, "dashboard": {"cube": cube, "words": tables["words_yearly"]}}
    for name, data in pages.items():
        template = (ROOT / f"scripts/{'report' if name == 'index' else name}_template.html").read_text(encoding="utf-8")
        blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
        page = template.replace("/*DATA*/null", blob).replace("/*CHART*/", script)
        (ROOT / f"docs/{name}.html").write_text(page, encoding="utf-8")


if __name__ == "__main__":
    main()
