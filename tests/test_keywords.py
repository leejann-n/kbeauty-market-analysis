import sqlite3
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from keywords import count  # noqa: E402


class KeywordTest(unittest.TestCase):
    def test_one_company_cannot_make_a_trend(self):
        con = sqlite3.connect(":memory:")
        con.execute("CREATE TABLE items (year INT, company_id TEXT, item TEXT)")
        rows = [(y, f"c{i}", "크림") for y in range(2021, 2027) for i in range(200)]
        rows += [(2022, f"c{i}", "비건 크림") for i in range(10)] + [(2025, f"c{i}", "비건 크림") for i in range(10)]
        rows += [(2025, "big", "비건 토너")] * 200                      # 한 업체의 대량 보고
        rows += [(2022, f"c{i}", "PDRN 앰플") for i in range(5)] + [(2025, f"c{i}", "피디알엔 앰플") for i in range(150)]
        con.executemany("INSERT INTO items VALUES (?,?,?)", rows)
        verdict = {r["word"]: r["verdict"] for r in count(con)[0]}
        self.assertEqual(verdict["비건"], "뚜렷한 변화 없음")
        self.assertEqual(verdict["PDRN"], "떴다")
        self.assertEqual(verdict["쑥"], "건수 부족")


if __name__ == "__main__":
    unittest.main()
