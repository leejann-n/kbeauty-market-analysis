"""data/kbeauty_raw.zip을 SQLite(data/kbeauty.db)의 raw_items 표로 옮긴다. 값은 바꾸지 않는다."""

import json
import re
import sqlite3
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load(source: Path, target: Path) -> int:
    with zipfile.ZipFile(source) as z:
        rows = [json.loads(line) for line in z.read("items.jsonl").decode("utf-8").split("\n") if line]
    names = sorted({n for r in rows for n in r})
    bad = [n for n in names if not re.fullmatch(r"\w+", n)]
    if not rows or bad:
        raise ValueError(f"읽을 수 없는 자료입니다(행 {len(rows)}개, 잘못된 항목 이름 {bad})")
    text = lambda v: None if v is None else v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
    con = sqlite3.connect(target)
    with con:
        con.execute("DROP TABLE IF EXISTS raw_items")
        con.execute("CREATE TABLE raw_items (" + ", ".join('"' + n + '" TEXT' for n in names) + ")")
        con.executemany(f"INSERT INTO raw_items VALUES ({','.join('?' * len(names))})",
                        ([text(r.get(n)) for n in names] for r in rows))
    con.close()
    return len(rows)


if __name__ == "__main__":
    print(f"raw_items: {load(ROOT / 'data/kbeauty_raw.zip', ROOT / 'data/kbeauty.db'):,}행")
