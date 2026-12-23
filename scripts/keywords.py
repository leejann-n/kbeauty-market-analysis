"""Q6. 미리 정한 단어가 제품명에 얼마나 나오는지 센다. (단어 목록과 기준은 docs/ANALYSIS_PLAN.md)"""

import re
import sqlite3
from collections import Counter

WORDS = {
    "PDRN": r"pdrn|피디알엔|피디아르엔|연어|살몬|샐몬", "엑소좀": r"엑소좀|exosome", "레티놀": r"레티놀|레티날|retin",
    "시카": r"시카|병풀|센텔라|cica", "콜라겐": r"콜라겐|collagen", "펩타이드": r"펩타이드|펩티드|peptide",
    "히알루론": r"히알루|hyalu", "비타민": r"비타|vita", "나이아신": r"나이아신|niacin", "글루타치온": r"글루타치온|gluta",
    "프로바이오틱스": r"락토|바이옴|바이오틱|biome", "세라마이드": r"세라마이드|ceramide", "달팽이": r"달팽이|스네일|snail",
    "마유": r"마유", "제비집": r"제비집|버드네스트", "골드": r"골드|황금|gold|24k", "캐비어": r"캐비어|캐비아|caviar",
    "줄기세포": r"줄기세포|스템셀|stemcell", "티트리": r"티트리|teatree", "어성초": r"어성초", "쑥": r"쑥",
    "바쿠치올": r"바쿠치올|bakuchiol", "트라넥삼": r"트라넥", "스피큘·니들·샷": r"스피큘|니들|샷|spicule|shot", "비건": r"비건|vegan",
}
# 결과를 본 뒤 자동 추출로 찾은 단어. 미리 정한 목록과 섞지 않는다.
EXPLORED = {"NMN": r"엔엠엔|nmn", "스킨부스터": r"스킨부스터", "하이드로겔마스크": r"하이드로겔마스크|하이드로겔마스크팩"}


def count(con: sqlite3.Connection) -> tuple[list[dict], list[dict]]:
    rows = [(y, co, re.sub(r"\s", "", name).lower())
            for y, co, name in con.execute("SELECT year, company_id, item FROM items WHERE year >= 2014")]
    total = Counter(y for y, _, _ in rows)
    before, after = (2021, 2022, 2023), (2024, 2025, 2026)
    base = {p: sum(total[y] for y in p) for p in (before, after)}
    summary, yearly = [], [{"year": y} for y in sorted(total)]
    for group, words in (("미리 정한 단어", WORDS), ("탐색", EXPLORED)):
        for word, pattern in words.items():
            hits = [(y, co) for y, co, name in rows if re.search(pattern, name)]
            by_year = Counter(y for y, _ in hits)
            for r in yearly:
                r[word] = round(1000 * by_year[r["year"]] / total[r["year"]], 1)
            top = Counter(co for y, co in hits if y >= 2021).most_common(1)
            top_id = top[0][0] if top else None

            def rate(period, skip=None):
                n = sum(1 for y, co in hits if y in period and co != skip)
                size = base[period] - (sum(1 for y, co, _ in rows if y in period and co == skip) if skip else 0)
                return 1000 * n / size

            a, b = rate(before), rate(after)
            n = sum(by_year[y] for y in before + after)
            ratio, ratio_ex = b / max(a, 1e-9), rate(after, top_id) / max(rate(before, top_id), 1e-9)
            verdict = ("탐색" if group == "탐색" else "건수 부족" if n < 100 else "떴다" if ratio >= 2 and ratio_ex >= 2
                       else "졌다" if ratio <= .5 and ratio_ex <= .5 else "뚜렷한 변화 없음")
            summary.append({"group": group, "word": word, "products": n, "before": round(a, 1), "after": round(b, 1),
                            "ratio": round(ratio, 2), "ratio_ex_top_company": round(ratio_ex, 2),
                            "companies_2026": len({co for y, co in hits if y == 2026}), "verdict": verdict})
    summary.sort(key=lambda r: (r["group"] == "탐색", -r["ratio"]))
    return summary, yearly


def cube(con: sqlite3.Connection) -> dict:
    """대시보드용 집계: [업체 번호, 연도, 기능 비트, 수입 여부, 건수]. 제품명은 넣지 않는다."""
    names, first = {}, {}
    for co, name, y in con.execute("SELECT company_id, company, year FROM items ORDER BY report_date"):
        names[co] = name  # 가장 최근 상호
        first.setdefault(co, y)
    ids = {co: i for i, co in enumerate(names)}
    data = con.execute("""SELECT company_id, year, whitening + 2*wrinkle + 4*uv + 8*hair_color + 16*hair_loss
                                 + 32*(acne OR hair_removal OR unknown) AS mask, origin = '수입' AS imp, COUNT(*)
                          FROM items WHERE year >= 2014 GROUP BY 1, 2, 3, 4""")
    return {"names": list(names.values()), "first": list(first.values()),
            "rows": [v for co, *rest in data for v in (ids[co], *rest)]}
