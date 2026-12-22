import io
import json
import subprocess
import sys
import threading
import unittest
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from pathlib import Path

from reportcheck.api import Handler
from reportcheck.core import InputError, validate


ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples"
RULES = json.loads((EX / "sales.json").read_text())
HEADER = (EX / "weekly.csv").read_text().splitlines()[0]


class CheckerTests(unittest.TestCase):
    def check(self, content):
        return validate(io.StringIO(content, newline=""), RULES)

    def test_good(self):
        self.assertTrue(self.check((EX / "weekly.csv").read_text())["valid"])

    def test_two_errors(self):
        result = self.check((EX / "broken.csv").read_text())
        self.assertEqual([(e["line"], e["column"]) for e in result["errors"]],
                         [(2, "country_description"), (2, "invoice_date")])

    def test_multiline_and_bom(self):
        result = self.check("\ufeff" + HEADER + '\r\nCA,"a,\nb",,\r\nIN,x,,')
        self.assertEqual(result["errors"][0]["line"], 4)

    def test_width(self):
        self.assertEqual(self.check(HEADER + "\nx,y")["errors"][0]["column"], None)

    def test_invalid_inputs(self):
        for text in ("", "x,y\n", "x,x\n", HEADER + '\n"x'):
            with self.subTest(text=text), self.assertRaises(InputError):
                self.check(text)
        with self.assertRaises(InputError):
            validate(io.StringIO(HEADER), {"rules": [{}]})

    def test_capped_examples_exact_count(self):
        result = self.check(HEADER + "\n" + "IN,x,,\n" * 105)
        self.assertEqual((result["error_count"], len(result["errors"])), (105, 100))

    def test_cli_exit_codes(self):
        for name, code in [("weekly.csv", 0), ("broken.csv", 1), ("missing.csv", 2)]:
            run = subprocess.run([sys.executable, "-m", "reportcheck.cli", str(EX / name),
                                  "--rules", str(EX / "sales.json"), "--json"],
                                 cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(run.returncode, code, run.stderr)
            if code != 2:
                self.assertEqual(json.loads(run.stdout)["valid"], code == 0)

    def test_http(self):
        with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
            worker = threading.Thread(target=server.serve_forever)
            worker.start()
            try:
                for body, status in [(json.dumps({"csv": (EX / "broken.csv").read_text(), **RULES}), 200),
                                     ("{}", 400)]:
                    conn = HTTPConnection(*server.server_address, timeout=3)
                    try:
                        conn.request("POST", "/validate", body, {"Content-Type": "application/json"})
                        resp = conn.getresponse()
                        self.assertEqual(resp.status, status)
                        if status == 200:
                            self.assertEqual(json.load(resp), self.check((EX / "broken.csv").read_text()))
                    finally:
                        conn.close()
            finally:
                server.shutdown()
                worker.join()
