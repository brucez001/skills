import json
import runpy
import subprocess
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "skills/ask-claude/scripts/check.py"
check_connection = runpy.run_path(str(SCRIPT))["main"]


class ConnectionTest(unittest.TestCase):
    def run_check(self, reply, returncode=0, args=()):
        response = subprocess.CompletedProcess([], returncode, json.dumps(reply), "")
        with patch("shutil.which", return_value="/local/claude"), \
             patch("subprocess.check_output", return_value="test version"), \
             patch("subprocess.run", return_value=response) as run, \
             redirect_stdout(StringIO()):
            check_connection(args)
        return run.call_args.args[0]

    def test_checks_live_connection_with_normal_settings(self):
        args = self.run_check({"type": "result", "subtype": "success", "is_error": False, "result": "OK"})
        self.assertEqual(args[:2], ["/local/claude", "-p"])
        self.assertEqual(args[args.index("--tools") + 1], "")
        self.assertNotIn("--safe-mode", args)
        self.assertNotIn("--bare", args)
        self.assertNotIn("--model", args)

    def test_probes_the_selected_model(self):
        args = self.run_check({"type": "result", "subtype": "success", "is_error": False, "result": "OK"},
                              args=["--model", "haiku"])
        self.assertEqual(args[args.index("--model") + 1], "haiku")

    def test_auth_error_with_success_subtype_is_a_failure(self):
        with self.assertRaisesRegex(SystemExit, "OAuth session expired"):
            self.run_check({"type": "result", "subtype": "success", "is_error": True,
                            "result": "OAuth session expired"})

    def test_failed_process_cannot_report_a_connection(self):
        with self.assertRaisesRegex(SystemExit, "status 1"):
            self.run_check({"type": "result", "subtype": "success", "is_error": False, "result": "OK"}, 1)
