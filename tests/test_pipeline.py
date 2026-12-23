import json
import sqlite3
import subprocess
import sys
import threading
import unittest
import zipfile
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from load_db import load  # noqa: E402

KEY = "test+key/abc=="


class Fake(BaseHTTPRequestHandler):
    calls = 0
    fail_page = None

    def log_message(self, *args):
        pass

    def do_GET(self):
        Fake.calls += 1
        parsed = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(parsed.query).items()}
        page, rows = int(q["pageNo"]), int(q["numOfRows"])
        status = 200
        if q["serviceKey"] != KEY:
            body = {"header": {"resultCode": "30", "resultMsg": "SERVICE KEY IS NOT REGISTERED ERROR."}}
        elif page == Fake.fail_page:
            status, body = 404, {}
        else:
            data = [{"SEQ": str(i), "NAME": f"크림{i}\u2028", "EMPTY": None} for i in range(250)]
            data[249] = data[248]
            body = {"header": {"resultCode": "00"}, "body": {"totalCount": 250, "items": data[(page - 1) * rows: page * rows]}}
        raw = json.dumps(body).encode()
        self.send_response(status)
        self.end_headers()
        self.wfile.write(raw)


class PipelineTest(unittest.TestCase):
    def setUp(self):
        Fake.calls, Fake.fail_page = 0, None
        self.server = HTTPServer(("127.0.0.1", 0), Fake)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.tmp = TemporaryDirectory()
        self.out = Path(self.tmp.name)

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.tmp.cleanup()

    def run_collect(self, key):
        import os
        env = {**os.environ, "DATA_GO_KR_SERVICE_KEY": key, "PYTHONUTF8": "1", "NO_PROXY": "127.0.0.1", "no_proxy": "127.0.0.1"}
        return subprocess.run([sys.executable, str(ROOT / "scripts/collect.py"), "--url",
                               f"http://127.0.0.1:{self.server.server_port}/svc/op", "--out", str(self.out)],
                              env=env, capture_output=True, text=True, encoding="utf-8")

    def test_collect_and_load(self):
        for key in (KEY, "test%2Bkey%2Fabc%3D%3D"):
            r = self.run_collect(key)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertNotIn("abc", r.stdout + r.stderr)
        with zipfile.ZipFile(self.out / "kbeauty_raw.zip") as z:
            m = json.loads(z.read("manifest.json"))
        self.assertEqual((m["total_count"], m["unique_rows"], m["exact_duplicates"]), (250, 249, 1))
        self.assertEqual(m["columns"]["EMPTY"]["missing_pct"], 100)
        self.assertEqual(load(self.out / "kbeauty_raw.zip", self.out / "t.db"), 249)
        con = sqlite3.connect(self.out / "t.db")
        self.assertEqual(con.execute("SELECT count(DISTINCT SEQ) FROM raw_items").fetchone()[0], 249)
        con.close()

    def test_resume(self):
        Fake.fail_page = 3
        self.assertEqual(self.run_collect(KEY).returncode, 1)
        Fake.fail_page, Fake.calls = None, 0
        self.assertEqual(self.run_collect(KEY).returncode, 0)
        self.assertEqual(Fake.calls, 2)  # 주소 확인 1번 + 못 받은 3쪽

    def test_wrong_key(self):
        r = self.run_collect("wrong-secret")
        self.assertEqual(r.returncode, 1)
        self.assertIn("활용신청", r.stderr)
        self.assertNotIn("wrong-secret", r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
