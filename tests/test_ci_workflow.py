"""回归测试：校验 .github/workflows/test.yml 与当前 v2 CLI 一致。"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "test.yml"


class CiWorkflowTests(unittest.TestCase):
    def test_workflow_does_not_reference_deleted_scripts_or_old_flags(self):
        text = WORKFLOW.read_text(encoding="utf-8")
        self.assertNotIn("scripts/daily_report.py", text)
        self.assertNotIn("Path('scripts')", text)
        self.assertNotIn('Path("scripts")', text)
        self.assertNotIn("examples/editorial.json", text)
        self.assertNotIn("--name-mode", text)
        self.assertNotIn("--owner-alias", text)
        self.assertIn("wechat_summary.py", text)
        self.assertIn("wechat_summary", text)
        self.assertIn("examples/semantic.weekly.json", text)

    def test_png_degradation_exit_code_and_status(self):
        with tempfile.TemporaryDirectory(prefix="ws_ci_deg_") as td:
            tmp = Path(td)
            cfg = tmp / "config.yaml"
            cfg.write_text("me:\n  names: [阿栗]\n", encoding="utf-8")
            out_root = tmp / "out"

            prep = subprocess.run(
                [
                    sys.executable, str(ROOT / "wechat_summary.py"), "prepare",
                    "--config", str(cfg),
                    "--source-json", str(ROOT / "examples" / "group-messages.json"),
                    "--chats", "独立开发者交流群,周末徒步小队",
                    "--period", "weekly",
                    "--date", "2026-10-21",
                    "--out-root", str(out_root),
                    "--json",
                ],
                capture_output=True, text=True, check=True,
            )
            run_dir = Path(json.loads(prep.stdout)["run_dir"])

            subprocess.run(
                [
                    sys.executable, str(ROOT / "wechat_summary.py"), "validate",
                    "--config", str(cfg),
                    "--run", str(run_dir),
                    "--semantic", str(ROOT / "examples" / "semantic.weekly.json"),
                ],
                capture_output=True, text=True, check=True,
            )

            env = dict(os.environ)
            env["PATH"] = ""
            res = subprocess.run(
                [
                    sys.executable, str(ROOT / "wechat_summary.py"), "render",
                    "--config", str(cfg),
                    "--run", str(run_dir),
                    "--theme", "newspaper",
                    "--format", "md,html,png",
                ],
                capture_output=True, text=True, env=env,
            )
            self.assertEqual(res.returncode, 2, res.stdout + res.stderr)
            report_dir = run_dir / "report"
            self.assertTrue((report_dir / "report.md").is_file())
            self.assertTrue((report_dir / "report.newspaper.html").is_file())
            self.assertFalse((report_dir / "report.newspaper.png").exists())
            status = json.loads((run_dir / "status.json").read_text(encoding="utf-8"))
            self.assertEqual(status["status"], "partial")
            self.assertEqual(status["reports"][0]["outputs"]["png:newspaper"], "skipped")


if __name__ == "__main__":
    unittest.main()
