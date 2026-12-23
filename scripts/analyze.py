"""sql/의 질의를 실행해 reports/tables/*.csv와 docs/index.html(리포트)을 만든다."""

import csv
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def run(db: Path) -> dict[str, list[dict]]:
    con = sqlite3.connect(db)
    con.row_factory = sqlite3.Row
    out = {}
    for path in sorted((ROOT / "sql").glob("*.sql")):
        out[path.stem] = [dict(r) for r in con.execute(path.read_text(encoding="utf-8"))]
    con.close()
    return out


def main() -> None:
    tables = run(ROOT / "data/kbeauty.db")
    folder = ROOT / "reports/tables"
    folder.mkdir(parents=True, exist_ok=True)
    for name, rows in tables.items():
        with (folder / f"{name}.csv").open("w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
        print(f"{name}: {len(rows)}행")
    template = (ROOT / "scripts/report_template.html").read_text(encoding="utf-8")
    page = template.replace("/*DATA*/null", json.dumps(tables, ensure_ascii=False))
    (ROOT / "docs/index.html").write_text(page, encoding="utf-8")


if __name__ == "__main__":
    main()
