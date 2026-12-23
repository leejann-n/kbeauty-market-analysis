"""식약처 '기능성화장품 보고품목정보'(공공데이터포털 15095680)를 전부 내려받는다.

사용(Windows): 1_collect.bat 더블클릭   /   직접 실행: python scripts/collect.py
설치할 패키지는 없다(파이썬 3.10 이상, 표준 라이브러리만 사용).

- 인증키는 환경 변수 → .env → 직접 입력 순서로 찾고, 화면·로그·파일에 남기지 않는다.
- 받은 페이지는 저장해 두므로, 중간에 끊겨도 다시 실행하면 이어서 받는다.
- 이 API는 오류도 HTTP 200으로 보낼 수 있어 본문의 resultCode로 성공을 판단한다.
"""

import argparse
import getpass
import json
import math
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KEY_NAME = "DATA_GO_KR_SERVICE_KEY"
BASE = "https://apis.data.go.kr/1471000/FtnltCosmRptPrdlstInfoService01"
# 공개 문서에 새 버전(01)의 상세 주소가 적혀 있지 않아 차례로 시도한다.
CANDIDATES = [f"{BASE}/getRptPrdlstInq01", f"{BASE}/getRptPrdlstInq",
              f"{BASE}/getFtnltCosmRptPrdlstInfoService01"]
ACCESS_CODES = {"20", "22", "30", "31", "32"}
ACCESS_HELP = """인증키나 활용신청을 확인해 주세요.
  1) https://www.data.go.kr/data/15095680/openapi.do 에서 [활용신청]을 했는지
  2) 방금 신청했다면 적용될 때까지 기다렸다가 다시 실행
  3) 마이페이지의 일반 인증키를 끝까지 복사했는지"""


class ApiError(RuntimeError):
    def __init__(self, message: str, access: bool = False) -> None:
        super().__init__(message)
        self.access = access


def read_key() -> str:
    key = os.environ.get(KEY_NAME, "")
    env = ROOT / ".env"
    if not key and env.exists():
        for line in env.read_text(encoding="utf-8-sig").splitlines():
            name, sep, value = line.partition("=")
            if sep and name.strip() == KEY_NAME:
                key = value.strip().strip("\"'")
    if not key:
        print("공공데이터포털 인증키를 붙여넣고 Enter를 누르세요. (입력해도 화면에는 보이지 않습니다)")
        key = getpass.getpass("인증키: ").strip()
    # 포털의 'Encoding' 키를 넣어도 되도록 한 번 풀어 둔다. ('Decoding' 키는 그대로다)
    return urllib.parse.unquote(key) if "%" in key else key


def request_page(url: str, key: str, page: int, rows: int, retries: int = 4) -> dict:
    query = urllib.parse.urlencode({"serviceKey": key, "type": "json", "pageNo": page, "numOfRows": rows})
    problem = ""
    for attempt in range(retries + 1):
        if attempt:
            time.sleep(min(2 ** (attempt - 1), 8))
        try:
            with urllib.request.urlopen(f"{url}?{query}", timeout=60) as response:
                text = response.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as error:
            if error.code in (401, 403):
                raise ApiError(f"접근이 거부됐습니다(HTTP {error.code}).", access=True) from None
            if error.code in (400, 404):
                raise ApiError(f"주소가 맞지 않습니다(HTTP {error.code}).") from None
            problem = f"HTTP {error.code}"
            continue
        except (urllib.error.URLError, TimeoutError, ConnectionError) as error:
            # 원래 메시지에는 주소(인증키 포함)가 들어갈 수 있어 종류만 남긴다.
            problem = f"연결 오류({type(error).__name__})"
            continue
        return parse(text)
    raise ApiError(f"{retries + 1}번 시도했지만 실패했습니다: {problem}")


def parse(text: str) -> dict:
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        upper = text.upper()
        denied = any(w in upper for w in ("SERVICE_KEY", "SERVICE KEY", "ACCESS_DENIED", "ACCESS DENIED",
                                          "UNAUTHORIZED", "FORBIDDEN", "EXCEEDS", "EXPIRED"))
        raise ApiError("인증 문제로 보이는 응답입니다." if denied else "JSON이 아닌 응답입니다.", access=denied) from None
    data = data.get("response", data)
    header, body = data.get("header") or {}, data.get("body") or {}
    code = str(header.get("resultCode", ""))
    if code != "00":
        raise ApiError(f"API 오류 [{code}] {header.get('resultMsg', '')}", access=code in ACCESS_CODES)
    items = body.get("items") or []
    if isinstance(items, dict):
        items = items.get("item") or []
    if isinstance(items, dict):
        items = [items]
    items = [i["item"] if set(i) == {"item"} else i for i in items]
    return {"total": int(body["totalCount"]), "items": items}


def find_url(urls: list[str], key: str) -> str:
    denied = False
    for url in urls:
        try:
            page = request_page(url, key, 1, 1, retries=1)
        except ApiError as error:
            denied = denied or error.access
            print(f"  - {url.rsplit('/', 1)[1]}: {error}")
            continue
        if page["items"]:
            return url
        print(f"  - {url.rsplit('/', 1)[1]}: 데이터가 0건입니다")
    if denied:
        raise ApiError(ACCESS_HELP)
    raise ApiError("맞는 주소를 찾지 못했습니다. 포털 상세 페이지에서 '보고품목정보 조회'의 요청주소를 복사해\n"
                   "  python scripts/collect.py --url 복사한주소   로 실행해 주세요.")


def describe(rows: list[dict]) -> dict:
    """항목별 빈 값 비율, 값 종류 수, 예시. 분석을 설계하기 전에 구조를 확인하는 용도다."""
    values: dict[str, Counter] = defaultdict(Counter)
    for row in rows:
        for name, value in row.items():
            text = "" if value is None else str(value).strip()
            if text:
                values[name][text] += 1
    names = sorted({n for r in rows for n in r})
    return {n: {"missing_pct": round(100 * (1 - sum(values[n].values()) / len(rows)), 2),
                "distinct": len(values[n]),
                "top": [[v[:60], c] for v, c in values[n].most_common(5)]} for n in names}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", help="요청주소를 직접 지정")
    parser.add_argument("--rows", type=int, default=100, help="한 번에 받을 행 수")
    parser.add_argument("--out", type=Path, default=ROOT / "data")
    args = parser.parse_args()
    try:
        key = read_key()
        if not key:
            raise ApiError("인증키가 비어 있습니다.")
        print("주소를 확인하는 중...")
        url = find_url([args.url.split("?")[0]] if args.url else CANDIDATES, key)
        # 이어받기는 같은 날짜 안에서만 한다. 날짜가 다르면 목록이 달라졌을 수 있다.
        day = datetime.now().strftime("%Y%m%d")
        pages_dir = args.out / "raw" / day
        pages_dir.mkdir(parents=True, exist_ok=True)
        rows, seen, total, page_no, duplicates = [], set(), None, 1, 0
        while total is None or page_no <= math.ceil(total / args.rows):
            path = pages_dir / f"n{args.rows}_p{page_no:05d}.json"
            if path.exists():
                page = json.loads(path.read_text(encoding="utf-8"))
            else:
                page = request_page(url, key, page_no, args.rows)
                tmp = path.with_suffix(".tmp")
                tmp.write_text(json.dumps(page, ensure_ascii=False), encoding="utf-8")
                tmp.replace(path)
            if not page["items"]:
                raise ApiError(f"{page_no}쪽이 비어 있습니다. --rows 100 으로 다시 실행해 주세요.")
            if total is None and len(page["items"]) < min(args.rows, page["total"]):
                raise ApiError(f"한 번에 {len(page['items'])}행만 옵니다. --rows {len(page['items'])} 로 다시 실행해 주세요.")
            total = page["total"]
            for item in page["items"]:
                mark = json.dumps(item, ensure_ascii=False, sort_keys=True)
                if mark in seen:
                    duplicates += 1
                else:
                    seen.add(mark)
                    rows.append(item)
            if page_no % 20 == 0 or page_no * args.rows >= total:
                print(f"  {min(page_no * args.rows, total):,} / {total:,}행")
            page_no += 1
        manifest = {"source": "식품의약품안전처_기능성화장품 보고품목정보 (data.go.kr 15095680)", "endpoint": url,
                    "collected_at": datetime.now().astimezone().isoformat(timespec="seconds"),
                    "total_count": total, "unique_rows": len(rows), "exact_duplicates": duplicates,
                    "columns": describe(rows)}
        target = args.out / "kbeauty_raw.zip"
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("items.jsonl", "\n".join(json.dumps(r, ensure_ascii=False) for r in rows))
            z.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))
    except ApiError as error:
        print(f"\n[중단] {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\n중단했습니다. 다시 실행하면 이어서 받습니다.", file=sys.stderr)
        return 1
    print(f"\n완료: 고유 {len(rows):,}행 (완전히 같은 행 {duplicates:,}개 제외)")
    for name, info in manifest["columns"].items():
        print(f"  {name}: 빈 값 {info['missing_pct']}%, 값 {info['distinct']:,}종")
    print(f"\n이 파일을 Claude 채팅에 올려 주세요: {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
