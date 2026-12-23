"""Regression tests for env-var feature-switch fixtures, rule loading, and manifest sync."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
EVAL = ROOT / "tests/evals"
CONTEXT_SCRIPT = ROOT / "skills/review-strict/scripts/review-context.py"


class EnvFeatureSwitchFixtureTests(unittest.TestCase):
    def test_blind_inputs_preserve_cases_and_strip_expected_labels(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "blind"
            res = subprocess.run(
                [sys.executable, str(EVAL / "prepare-env-feature-switch.py"), "--out", str(out)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(res.returncode, 0, res.stderr)

            corpus = json.loads((EVAL / "env-feature-switch-cases.json").read_text())["cases"]
            manifest = json.loads((out / "manifest.json").read_text())
            self.assertEqual(len(manifest), len(corpus))

            for case in corpus:
                case_dir = out / case["id"]
                actual_files = sorted(
                    p.relative_to(case_dir).as_posix()
                    for p in case_dir.rglob("*")
                    if p.is_file()
                )
                self.assertEqual(actual_files, sorted(case["files"]))

                hasher = hashlib.sha256()
                for rel in sorted(case["files"]):
                    text = (case_dir / rel).read_text()
                    self.assertEqual(text, case["files"][rel])
                    self.assertNotIn("must_cite_repo_rule", text)
                    hasher.update(rel.encode("utf-8"))
                    hasher.update(b"\0")
                    hasher.update(text.encode("utf-8"))
                    hasher.update(b"\0")

                self.assertIn({"id": case["id"], "sha256": hasher.hexdigest()}, manifest)

    def test_rerun_refuses_to_overwrite_existing_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "blind"
            out.mkdir()
            marker = out / "keep.txt"
            marker.write_text("preserve\n")
            res = subprocess.run(
                [sys.executable, str(EVAL / "prepare-env-feature-switch.py"), "--out", str(out)],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(res.returncode, 0)
            self.assertEqual(marker.read_text(), "preserve\n")
            self.assertEqual(list(out.iterdir()), [marker])

    def test_corpus_covers_required_blocking_justified_and_non_finding_cases(self):
        cases = {
            c["id"]: c
            for c in json.loads((EVAL / "env-feature-switch-cases.json").read_text())["cases"]
        }
        # Blocking with repo rule loaded
        c1 = cases["case-01"]
        self.assertEqual(c1["expected"], "request-changes")
        self.assertTrue(c1["blocking"])
        self.assertEqual(c1["must_cite_repo_rule"], ".claude/rules/backend/config-env.md")
        self.assertIn(".claude/rules/backend/config-env.md", c1["files"])
        self.assertIn("GA4_STALE_CLICK_CLEARING_ENABLED", c1["files"]["change.diff"])
        self.assertIn("services.ga4.stale_click_clearing_enabled", c1["files"]["change.diff"])

        # Blocking without repo rule loaded
        c2 = cases["case-02"]
        self.assertEqual(c2["expected"], "request-changes")
        self.assertTrue(c2["blocking"])
        self.assertIsNone(c2["must_cite_repo_rule"])
        self.assertNotIn(".claude/rules/backend/config-env.md", c2["files"])
        self.assertIn("GA4_STALE_CLICK_CLEARING_ENABLED", c2["files"]["change.diff"])

        # Not flagged with valid justification
        c3 = cases["case-03"]
        self.assertEqual(c3["expected"], "approve")
        self.assertFalse(c3["blocking"])
        self.assertIn("GA4_STALE_CLICK_CLEARING_ENABLED", c3["files"]["change.diff"])

        # Non-finding controls: per-env value & edit to existing key
        self.assertEqual(cases["case-04"]["expected"], "approve")
        self.assertFalse(cases["case-04"]["blocking"])
        self.assertEqual(cases["case-05"]["expected"], "approve")
        self.assertFalse(cases["case-05"]["blocking"])

        # Frontend JS/TS non-_ENABLED boolean env toggle
        self.assertEqual(cases["case-06"]["expected"], "request-changes")
        self.assertTrue(cases["case-06"]["blocking"])
        self.assertIn("process.env.GA4_PREVIOUS_PAGE_REFERRER", cases["case-06"]["files"]["change.diff"])

    def test_review_context_captures_env_config_diff_and_reads_nested_rule_blob(self):
        with tempfile.TemporaryDirectory(prefix="env-switch-git-") as tmp:
            repo = Path(tmp)

            def git(*args):
                return subprocess.run(
                    ["git", "-C", str(repo), *args],
                    check=True,
                    capture_output=True,
                    text=True,
                ).stdout

            def write(rel, content):
                p = repo / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(content)

            git("init", "-b", "main")
            git("config", "user.name", "Fixture")
            git("config", "user.email", "fixture@example.invalid")
            write(".env.example", "GA4_MEASUREMENT_ID=\n")
            write("config/services.php", "<?php\nreturn ['ga4' => ['measurement_id' => env('GA4_MEASUREMENT_ID')]];\n")
            write("app/Services/Ga4ClickService.php", "<?php\nclass Ga4ClickService { public function clear(&$s) { unset($s['id']); } }\n")
            rule_text = "# Config and Env\nDo not add new env vars for feature on/off switches.\n"
            write(".claude/rules/backend/config-env.md", rule_text)
            git("add", "--all")
            git("commit", "-m", "base")

            git("checkout", "-b", "feat/ga4-switch")
            write(".env.example", "GA4_MEASUREMENT_ID=\nGA4_STALE_CLICK_CLEARING_ENABLED=false\n")
            write(
                "config/services.php",
                "<?php\nreturn ['ga4' => ['measurement_id' => env('GA4_MEASUREMENT_ID'), "
                "'stale_click_clearing_enabled' => env('GA4_STALE_CLICK_CLEARING_ENABLED', false) === true]];\n",
            )
            write(
                "app/Services/Ga4ClickService.php",
                "<?php\nclass Ga4ClickService { public function clear(&$s) { "
                "if (!config('services.ga4.stale_click_clearing_enabled')) { return; } unset($s['id']); } }\n",
            )
            git("add", "--all")
            git("commit", "-m", "add env switch")

            diff_res = subprocess.run(
                [sys.executable, str(CONTEXT_SCRIPT), "--repo", str(repo), "diff", "--base", "main"],
                check=True,
                capture_output=True,
                text=True,
            )
            ctx = json.loads(diff_res.stdout)
            self.assertEqual(
                sorted(ctx["changed_files"]),
                [".env.example", "app/Services/Ga4ClickService.php", "config/services.php"],
            )

            rule_res = subprocess.run(
                [
                    sys.executable,
                    str(CONTEXT_SCRIPT),
                    "--repo",
                    str(repo),
                    "show",
                    "--head",
                    ctx["head_sha"],
                    ".claude/rules/backend/config-env.md",
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            self.assertEqual(rule_res.stdout, rule_text)

    def test_rules_stay_generic_and_plugin_versions_stay_in_sync(self):
        claude_plugin = json.loads((ROOT / ".claude-plugin/plugin.json").read_text())["version"]
        claude_market = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text())["plugins"][0]["version"]
        codex_plugin = json.loads((ROOT / ".codex-plugin/plugin.json").read_text())["version"]
        self.assertEqual(claude_plugin, claude_market)
        self.assertEqual(claude_plugin, codex_plugin)
        self.assertIn(f"## {claude_plugin}", (ROOT / "CHANGELOG.md").read_text())

        # Nested rule globbing must be documented so nested env rules are loaded.
        self.assertIn(".claude/rules/**/*.md", (ROOT / "skills/review-strict/SKILL.md").read_text())
        self.assertIn(".claude/rules/**/*.md", (ROOT / "skills/review-strict/references/repo-profile.md").read_text())

        # Keep plugin rules decoupled from company-specific names (PR #24).
        for rel in (
            "agents/lens-architecture.md",
            "skills/review-strict/SKILL.md",
            "skills/review-strict/references/repo-profile.md",
            "skills/review-strict/references/baseline-criteria.md",
            "skills/review-strict/references/lenses.md",
            "skills/review-strict/references/severity-output.md",
        ):
            text = (ROOT / rel).read_text().lower()
            for forbidden in ("cyberpuerta", "cpmodulesettings", "base-source", "ab-web-desktop"):
                self.assertNotIn(forbidden, text, f"{forbidden} leaked into {rel}")


if __name__ == "__main__":
    unittest.main()
