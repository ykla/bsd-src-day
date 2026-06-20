import os
import sys
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import generate_changelog as g


class TestIsTrivial(unittest.TestCase):
    def test_fix_spelling_is_trivial(self):
        commit = {"message": "fix spelling in README", "category": "other"}
        self.assertTrue(g.is_trivial(commit, "freebsd-doc"))

    def test_bump_port_revision_is_trivial(self):
        commit = {"message": "Bump port revision", "category": "other"}
        self.assertTrue(g.is_trivial(commit, "freebsd-ports"))

    def test_real_feature_not_trivial(self):
        commit = {"message": "Add new feature for VFS layer", "category": "feature"}
        self.assertFalse(g.is_trivial(commit, "freebsd-src"))


class TestClassifyCommit(unittest.TestCase):
    def test_cve_classified_as_security(self):
        commit = {"message": "Fix CVE-2025-1234 in OpenSSL component", "body": ""}
        self.assertEqual(g.classify_commit(commit, "freebsd-src"), "security")

    def test_kernel_panic_classified_as_stability(self):
        commit = {"message": "Fix kernel panic in network stack", "body": ""}
        self.assertEqual(g.classify_commit(commit, "freebsd-src"), "stability")

    def test_new_driver_classified_as_feature(self):
        commit = {"message": "Add new driver for PCIe device", "body": ""}
        self.assertEqual(g.classify_commit(commit, "freebsd-src"), "feature")

    def test_bump_version_classified_as_dependency(self):
        commit = {"message": "bump llvm to version 18.1.0", "body": ""}
        self.assertEqual(g.classify_commit(commit, "freebsd-ports"), "dependency")

    def test_todo_classified_as_todo(self):
        commit = {"message": "Refactor module", "body": "TODO: add tests later"}
        self.assertEqual(g.classify_commit(commit, "freebsd-src"), "todo")

    def test_priority_security_over_stability(self):
        commit = {"message": "Fix panic and CVE-2025-9999 in crypto", "body": ""}
        self.assertEqual(g.classify_commit(commit, "freebsd-src"), "security")

    def test_unrelated_returns_other(self):
        commit = {"message": "Update documentation index", "body": ""}
        self.assertEqual(g.classify_commit(commit, "freebsd-doc"), "other")


class TestIsSignificant(unittest.TestCase):
    def test_security_category_is_significant(self):
        commit = {"message": "CVE-2025-8888", "category": "security", "files": []}
        self.assertTrue(g.is_significant(commit, "freebsd-src"))

    def test_source_file_change_significant(self):
        commit = {
            "message": "Tweak internal logic",
            "category": "other",
            "files": ["sys/kern/kern_proc.c"],
        }
        self.assertTrue(g.is_significant(commit, "freebsd-src"))

    def test_toplevel_makefile_significant(self):
        commit = {
            "message": "Refactor build",
            "category": "other",
            "files": ["Makefile"],
        }
        self.assertTrue(g.is_significant(commit, "freebsd-src"))

    def test_ports_only_makefile_and_distinfo_not_significant(self):
        commit = {
            "message": "Update x11/someport",
            "category": "other",
            "files": ["x11/someport/Makefile", "x11/someport/distinfo"],
        }
        self.assertFalse(g.is_significant(commit, "freebsd-ports"))

    def test_ports_with_source_file_significant(self):
        commit = {
            "message": "Patch in a port",
            "category": "other",
            "files": [
                "x11/someport/Makefile",
                "x11/someport/distinfo",
                "x11/someport/files/patch-src.c",
            ],
        }
        self.assertTrue(g.is_significant(commit, "freebsd-ports"))

    def test_many_files_significant(self):
        commit = {
            "message": "Large refactor",
            "category": "other",
            "files": [f"doc/ch{i}.txt" for i in range(8)],
        }
        self.assertTrue(g.is_significant(commit, "freebsd-doc"))

    def test_keyword_hit_significant(self):
        commit = {
            "message": "Fix CVE-2025-7777",
            "category": "security",
            "files": [],
        }
        self.assertTrue(g.is_significant(commit, "freebsd-src"))


class TestTimeWindow(unittest.TestCase):
    def test_compute_window_subtracts_24h(self):
        fixed = datetime(2026, 5, 16, 14, 30, 0, tzinfo=timezone(timedelta(hours=8)))
        now, since = g.compute_window(now=fixed)
        self.assertEqual(now, fixed)
        self.assertEqual(since, fixed - timedelta(hours=24))

    def test_format_since_iso_has_timezone(self):
        fixed = datetime(2026, 5, 15, 14, 30, 0, tzinfo=timezone(timedelta(hours=8)))
        s = g.format_since_iso(fixed)
        self.assertTrue(s.endswith("+0800"))
        self.assertTrue(s.startswith("2026-05-15T14:30:00"))

    @patch("generate_changelog.datetime.datetime")
    def test_now_mock(self, mock_dt):
        mock_dt.now.return_value = datetime(
            2026, 5, 16, 12, 0, 0, tzinfo=timezone(timedelta(hours=8))
        )
        mock_dt.side_effect = lambda *args, **kw: datetime(*args, **kw)
        now, since = g.compute_window()
        self.assertEqual(
            since,
            datetime(2026, 5, 15, 12, 0, 0, tzinfo=timezone(timedelta(hours=8))),
        )


class TestRenderMarkdown(unittest.TestCase):
    def test_empty_significant_outputs_sentinel(self):
        now = datetime(2026, 5, 16, 12, 0, 0, tzinfo=timezone(timedelta(hours=8)))
        since = now - timedelta(hours=24)
        content = g.render_markdown([], now, since)
        self.assertEqual(content, "过去 24 小时内无重大变更记录。\n")

    def test_output_has_time_range_header(self):
        now = datetime(2026, 5, 16, 12, 0, 0, tzinfo=timezone(timedelta(hours=8)))
        since = now - timedelta(hours=24)
        commit = {
            "hash": "abcd1234ef5678",
            "repo": "freebsd-src",
            "author": "John Doe",
            "message": "Fix CVE-2025-1234 in crypto",
            "body": "",
            "files": ["sys/crypto/aes.c"],
            "category": "security",
        }
        content = g.render_markdown([commit], now, since)
        self.assertIn("覆盖时间范围", content)
        self.assertIn("(东八区)", content)
        self.assertIn("commit: abcd1234", content)
        self.assertIn("## ", content)

    def test_total_bullets_under_eight_when_many_commits(self):
        now = datetime(2026, 5, 16, 12, 0, 0, tzinfo=timezone(timedelta(hours=8)))
        since = now - timedelta(hours=24)
        commits = []
        for i in range(20):
            category = ["security", "stability", "feature", "dependency"][i % 4]
            commits.append({
                "hash": f"{i:08x}abcdef1234567890",
                "repo": "freebsd-src",
                "author": "Author",
                "message": f"commit message number {i}",
                "body": "",
                "files": [f"src/file{i}.c"],
                "category": category,
            })
        content = g.render_markdown(commits, now, since)
        bullet_lines = [
            line for line in content.split("\n") if line.startswith("- **[")
        ]
        self.assertLessEqual(len(bullet_lines), 8)

    def test_bullet_lines_within_160_chars(self):
        commit = {
            "hash": "abcd1234ef567890",
            "repo": "freebsd-src",
            "author": "John Doe",
            "message": "This is a very very very very very very very very very very very very very very very very very long commit summary message for testing line wrap.",
            "body": "",
            "files": [],
            "category": "feature",
        }
        line = g.format_bullet(commit)
        for sub in line.split("\n"):
            self.assertLessEqual(len(sub), 160 + 1)


class TestEnvVars(unittest.TestCase):
    def test_repos_dir_env_var(self):
        with patch.dict("os.environ", {"FREEBSD_CHANGELOG_REPOS_DIR": "/tmp/test-repos"}):
            mod = MagicMock()
            import importlib
            mod_path = g.__file__
            with open(mod_path, "rb") as f:
                src = f.read()
            code = compile(src, mod_path, "exec")
            ns = {
                "__file__": mod_path,
                "__name__": "generate_changelog_test",
            }
            exec(code, ns)
            self.assertEqual(str(ns["REPOS_DIR"]), "/tmp/test-repos")


class TestPriority(unittest.TestCase):
    def test_security_takes_priority_over_feature(self):
        commit = {
            "message": "Add new feature and fix CVE-2025-1111",
            "body": "",
        }
        self.assertEqual(g.classify_commit(commit, "freebsd-src"), "security")


if __name__ == "__main__":
    unittest.main()
