"""raw_items를 분석용 items 표로 정제한다.

핵심 규칙
- 기능 유형은 EE_NAME만 보면 안 된다. 자외선 차단·탈모·여드름은 EE_NAME에 없고
  EE_DOC_DATA(효능효과 문서) 본문에만 있다. 그래서 두 칸을 합쳐서 판정하고, SPF 값이 있으면 자외선 차단으로 본다.
- 근거가 없으면 제품명으로 추정하지 않고 '미분류'(unknown=1)로 둔다.
- 업체는 이름이 아니라 사업자등록번호로 묶는다(상호 변경, 업체번호 중복 때문).
"""

import html
import re
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RULES = {
    "whitening": r"미백",
    "wrinkle": r"주름",
    "uv": r"자외선|SPF",
    "hair_color": r"염모|염색|탈색|탈염|모발의색상",
    "hair_loss": r"탈모",
    "acne": r"여드름",
    "hair_removal": r"제모|체모",
}


def doc_text(doc: str | None) -> str:
    """효능효과 XML에서 본문만 꺼내 공백을 모두 없앤다. (띄어쓰기 표기가 제각각이라서)"""
    if not doc:
        return ""
    parts = re.findall(r"<!\[CDATA\[(.*?)\]\]>", doc, re.S)
    text = " ".join(parts) if parts else doc
    return re.sub(r"\s+", "", html.unescape(re.sub(r"<[^>]+>", " ", text)))


def parse_spf(value: str | None) -> int | None:
    """'50+', 'SPF 50+' → 51, '35' → 35. 50+는 50보다 높은 등급이라 51로 구분한다."""
    m = re.search(r"(\d+)\s*(\+?)", value or "")
    if not m:
        return None
    number = int(m.group(1))
    return 51 if number > 50 or (number == 50 and m.group(2)) else number


def classify(ee_name: str | None, ee_doc: str | None, spf: str | None) -> dict[str, int]:
    text = re.sub(r"\s+", "", ee_name or "") + "|" + doc_text(ee_doc)
    flags = {name: int(bool(re.search(rule, text))) for name, rule in RULES.items()}
    if (spf or "").strip():
        flags["uv"] = 1
    flags["unknown"] = int(not any(flags.values()))
    return flags


def build(db: Path) -> int:
    con = sqlite3.connect(db)
    rows = con.execute("""SELECT REPORT_DATE, BIZRNO, ENTP_NAME, ITEM_NAME, REPORT_FLAG_NAME,
                                 EE_NAME, EE_DOC_DATA, SPF, PA FROM raw_items""").fetchall()
    names = [*RULES, "unknown"]
    out = []
    for day, biz, company, item, flag, ee, doc, spf, pa in rows:
        flags = classify(ee, doc, spf)
        out.append((f"{day[:4]}-{day[4:6]}-{day[6:]}", int(day[:4]), biz or f"이름:{company}", company.strip(),
                    item.strip(), flag, parse_spf(spf), int(pa) if (pa or "").strip().isdigit() else None,
                    *(flags[n] for n in names)))
    with con:
        con.execute("DROP TABLE IF EXISTS items")
        con.execute("CREATE TABLE items (report_date TEXT, year INT, company_id TEXT, company TEXT, item TEXT, "
                    "origin TEXT, spf INT, pa INT, " + ", ".join(f"{n} INT" for n in names) + ")")
        con.executemany(f"INSERT INTO items VALUES ({','.join('?' * (8 + len(names)))})", out)
        con.execute("CREATE INDEX idx_items_year ON items(year, company_id)")
    con.close()
    return len(out)


if __name__ == "__main__":
    print(f"items: {build(ROOT / 'data/kbeauty.db'):,}행")
