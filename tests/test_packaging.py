"""Packaging: generated docs in sync, SKILL.md valid per the Agent Skills spec, bundle runs standalone,
and benchmark scores do not regress."""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

from humanizer_academic.api import load_modes

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("build", ROOT / "tools" / "build.py")
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)


class Packaging(unittest.TestCase):
    def test_thirteen_modes_one_default(self):
        modes = load_modes()
        self.assertEqual(len(modes), 13)
        self.assertEqual([m.id for m in modes.values() if m.default], ["audit"])

    def test_generated_tables_in_sync(self):
        self.assertEqual((ROOT / "references" / "modes.md").read_text(encoding="utf-8"), build.modes_reference())
        self.assertIn(build.mode_table(), (ROOT / "SKILL.md").read_text(encoding="utf-8"))

    def test_skill_md_valid(self):
        problems = [p for p in build.validate_skill(ROOT / "SKILL.md", "humanizer-academic-pro")]
        self.assertEqual(problems, [])

    def test_bundle_builds_and_runs_standalone(self):
        with tempfile.TemporaryDirectory() as d:
            old = build.DIST
            build.DIST = Path(d)
            try:
                out = build.cmd_skill()
            finally:
                build.DIST = old
            zips = list(Path(d).glob("*.zip"))
            self.assertEqual(len(zips), 1)
            with zipfile.ZipFile(zips[0]) as z:
                names = z.namelist()
            self.assertIn("humanizer-academic-pro/SKILL.md", names)
            self.assertIn("humanizer-academic-pro/rules/modes.toml", names)
            self.assertFalse(any("__pycache__" in n for n in names))
            sample = Path(d) / "s.md"
            sample.write_text("تم إستخدام المقياس.", encoding="utf-8")
            env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "HAP_RULES_DIR")}
            r = subprocess.run([sys.executable, "-I", str(out / "scripts" / "hap.py"), "check", str(sample), "--format", "json"],
                               capture_output=True, text=True, encoding="utf-8", env=env, cwd=d)
            self.assertEqual(json.loads(r.stdout)["findings"][0]["rule_id"], "AR_HAMZA_WASL", r.stderr)


class BenchmarkRegression(unittest.TestCase):
    """Floors set below the scores of the 3.0.0rc1 run, so that regressions fail CI."""

    def test_scores_floor(self):
        spec = importlib.util.spec_from_file_location("bench", ROOT / "benchmarks" / "run.py")
        bench = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(bench)
        det = bench.detection()
        self.assertGreaterEqual(det["by_group"]["all"]["precision"], 0.95)
        self.assertGreaterEqual(det["by_group"]["all"]["recall"], 0.88)
        self.assertEqual(det["autofix_protected_content_preserved"], f"{det['items']}/{det['items']}")
        integ = bench.integrity()
        self.assertGreaterEqual(integ["scores"]["precision"], 0.95)
        self.assertGreaterEqual(integ["scores"]["recall"], 0.88)


if __name__ == "__main__":
    unittest.main()
