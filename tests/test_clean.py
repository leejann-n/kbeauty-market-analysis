import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from clean import classify, parse_spf  # noqa: E402


class CleanTest(unittest.TestCase):
    def on(self, *args):
        return {k for k, v in classify(*args).items() if v}

    def test_name_only(self):
        self.assertEqual(self.on("피부의 미백에 도움을 준다. 피부의 주름개선에 도움을 준다.", None, None), {"whitening", "wrinkle"})

    def test_functions_found_only_in_document(self):
        doc = "<DOC><P><![CDATA[피부의 미 백에 도움을 준다.]]></P><P><![CDATA[자외선으로부터 피부를 보호한다.]]></P></DOC>"
        self.assertEqual(self.on(None, doc, None), {"whitening", "uv"})
        self.assertEqual(self.on(None, "<P><![CDATA[탈모 증상의 완화에 도움을 준다.]]></P>", ""), {"hair_loss"})

    def test_spf_means_uv_and_empty_is_unknown(self):
        self.assertEqual(self.on(None, None, "30"), {"uv"})
        self.assertEqual(self.on(None, None, " "), {"unknown"})

    def test_parse_spf(self):
        self.assertEqual([parse_spf(v) for v in ("50+", "SPF 50+", "50", "35", "", None)], [51, 51, 50, 35, None, None])


if __name__ == "__main__":
    unittest.main()
