import io
import json
import unittest
from contextlib import redirect_stdout, redirect_stderr
from unittest.mock import patch

from scripts import github_ruleset as rs


class RulesetTests(unittest.TestCase):
    def setUp(self):
        self.items = []
        self.writes = []
        self.runs = []
        self.statuses = []
        self.patch = patch.object(rs, "api", side_effect=self.api)
        self.patch.start()
        self.addCleanup(self.patch.stop)

    def api(self, path, method="GET", body=None):
        if method != "GET":
            self.writes.append((method, path, body))
            return {"name": "sample", "id": 8}
        if path == "repos/a/b":
            return {"default_branch": "main"}
        if "/rulesets?" in path:
            return self.items
        if "/rulesets/" in path:
            return next(i for i in self.items if path.endswith("/" + str(i["id"])))
        if path.endswith("/commits/main"):
            return {"sha": "abc"}
        if "/abc/check-runs?" in path:
            return {"check_runs": self.runs}
        if "/abc/statuses?" in path:
            return self.statuses
        self.fail(path)

    def run_cli(self, *args):
        with redirect_stdout(io.StringIO()) as output, redirect_stderr(io.StringIO()):
            rs.main(["--repo", "a/b", *args])
        if "--dry-run" in args:
            self.assertFalse(self.writes)
            return json.loads(output.getvalue())

    def existing(self):
        item = self.run_cli("--dry-run", "--check", "test", "--required-approvals", "2")
        item.update(id=7, source_type="Repository", updated_at="today")
        item["bypass_actors"].append({"actor_type": "Team", "actor_id": 12})
        item["rules"].append({"type": "required_signatures"})
        item["rules"][3]["parameters"]["required_status_checks"][0]["integration_id"] = 42
        self.items.append(item)
        return item

    def test_create(self):
        args = ["--branch", "release/x", "--ruleset-name", "release", "--check", "ci"]
        preview = self.run_cli("--dry-run", *args)
        self.assertEqual(preview["conditions"]["ref_name"]["include"], ["refs/heads/release/x"])
        self.assertEqual(preview["name"], "release")
        self.run_cli(*args)
        self.assertEqual(self.writes, [("POST", "repos/a/b/rulesets", preview)])

    def test_noop_preserves_policy(self):
        old = self.existing()
        preview = self.run_cli("--dry-run")
        self.assertEqual(preview, {k: old[k] for k in preview})
        self.run_cli()
        self.assertFalse(self.writes)

    def test_update_only_rules(self):
        old = self.existing()
        args = ["--check", "test", "--check", "build", "--check", "build"]
        rules = self.run_cli("--dry-run", *args)["rules"]
        self.assertEqual(rules[3]["parameters"]["required_status_checks"],
                         [{"context": "test", "integration_id": 42}, {"context": "build"}])
        self.assertEqual(rules[2], old["rules"][2])
        self.assertEqual(rules[-1], old["rules"][-1])
        self.run_cli(*args)
        self.assertEqual(self.writes, [("PUT", "repos/a/b/rulesets/7", {"rules": rules})])

    def test_discovery(self):
        self.runs = [{"name": "ci"}, {"name": " "}]
        self.statuses = [{"context": "ci"}, {"context": "build"}]
        rules = self.run_cli("--dry-run")["rules"]
        self.assertEqual(rules[-1]["parameters"]["required_status_checks"],
                         [{"context": "build"}, {"context": "ci"}])

    def test_empty(self):
        with self.assertRaises(ValueError):
            self.run_cli()
        rules = self.run_cli("--dry-run", "--allow-clear-checks")["rules"]
        self.assertNotIn("required_status_checks", [r["type"] for r in rules])

    def test_multiple_and_named(self):
        old = self.existing()
        self.items.append(dict(old, id=8, name="second"))
        with self.assertRaises(ValueError):
            self.run_cli()
        self.assertEqual(self.run_cli("--dry-run", "--ruleset-name", "second")["name"], "second")

    def test_shared_scope(self):
        old = self.existing()
        old["conditions"]["ref_name"]["include"].append("refs/heads/dev")
        with self.assertRaises(ValueError):
            self.run_cli("--ruleset-name", old["name"])
        self.assertFalse(self.writes)

    def test_inactive(self):
        self.existing()["enforcement"] = "disabled"
        with self.assertRaises(ValueError):
            self.run_cli()
        self.assertFalse(self.writes)

    def test_api_failure_cannot_clear_checks(self):
        with patch.object(rs, "discover", side_effect=OSError("unavailable")):
            with self.assertRaises(OSError):
                self.run_cli("--allow-clear-checks")
        self.assertFalse(self.writes)

    def test_concurrent_update(self):
        old = self.existing()
        newer = dict(old, updated_at="tomorrow")
        with patch.object(rs, "find_ruleset", return_value=old):
            self.items = [newer]
            with self.assertRaisesRegex(ValueError, "changed"):
                self.run_cli("--required-approvals", "1")
        self.assertFalse(self.writes)

    def test_pagination(self):
        with patch.object(rs, "api", side_effect=[[1] * 100, [2]]) as request:
            self.assertEqual(list(rs.pages("repos/a/b/rulesets?includes_parents=false")),
                             [1] * 100 + [2])
            request.assert_called_with("repos/a/b/rulesets?includes_parents=false&per_page=100&page=2")

    def test_read_only_preview_distinguishes_hidden_from_empty(self):
        old = self.existing()
        old["bypass_actors"] = []
        self.assertEqual(self.run_cli("--dry-run")["bypass_actors"], [])
        del old["bypass_actors"]
        with redirect_stdout(io.StringIO()) as output, redirect_stderr(io.StringIO()) as errors:
            rs.main(["--repo", "a/b", "--dry-run"])
        preview = json.loads(output.getvalue())
        self.assertNotIn("bypass_actors", preview)
        self.assertEqual(preview["rules"], old["rules"])
        self.assertIn("bypass_actors unavailable", errors.getvalue())
        self.assertFalse(self.writes)
