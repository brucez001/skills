import json
import shutil
import unittest

from test_mem_support import RepoCase, changes, check, note, stage, write


def decision(ident, status="accepted", extra=""):
    return (
        f"## {ident} A choice\n\n- Date: 2026-11-18\n- Status: {status}\n"
        f"- Choice: keep it.\n- Reason: it works.\n{extra}\n"
    )


def checks(data):
    return {e["check"] for e in data["errors"]}


class CheckBase(RepoCase):
    def setUp(self):
        super().setUp()
        self.run_id = self.start_run()["run_id"]

    def put(self, rel, text):
        write(self.repo, f".agents/memory/{rel}", text)

    def run_check(self, *args):
        return check(self.repo, *args)


class CleanRunTest(CheckBase):
    def test_no_staged_files_passes(self):
        code, data, _ = self.run_check("--apply")
        self.assertEqual(code, 0)
        self.assertEqual(data["applied"], [])

    def test_staged_files_are_copied_in_only_with_apply(self):
        stage(self.repo, "decisions.md", "# Decisions\n\n" + decision("D001"))
        stage(self.repo, "topics/queue.md", "# Queue\n")
        code, data, _ = self.run_check()
        self.assertEqual(code, 0)
        self.assertFalse((self.mem / "decisions.md").exists())

        code, data, _ = self.run_check("--apply")
        self.assertEqual(code, 0)
        self.assertEqual(sorted(data["applied"]), ["decisions.md", "topics/queue.md"])
        self.assertIn("## D001", (self.mem / "decisions.md").read_text())
        self.assertFalse((self.mem / ".state" / "runs" / self.run_id / "stage").exists())

    def test_check_without_a_recorded_run_is_an_error(self):
        shutil.rmtree(self.mem / ".state" / "runs" / self.run_id)
        code, _, err = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("changes.py", err)

    def test_dated_and_numbered_ids_are_both_valid(self):
        stage(self.repo, "decisions.md", "# Decisions\n\n" + decision("D007") + decision("D-2026-01-10") + decision("D-2026-01-10-retry"))
        stage(self.repo, "lessons.md", "# Lessons\n\n## L012 A rule\n\n- State: verified\n")
        code, data, _ = self.run_check()
        self.assertEqual(code, 0, data)


class MidRunEditTest(CheckBase):
    def test_a_live_file_edited_after_changes_stops_the_run_without_writing(self):
        stage(self.repo, "decisions.md", "# Decisions\n\n" + decision("D001"))
        self.put("state.md", "# State\n\nBruce edited this.\n")
        code, data, _ = self.run_check("--apply")
        self.assertEqual(code, 2)
        self.assertEqual(data["stale"]["changed"], ["state.md"])
        self.assertFalse((self.mem / "decisions.md").exists())
        self.assertTrue((self.mem / ".state" / "runs" / self.run_id / "stage" / "decisions.md").exists())

    def test_a_removed_file_and_a_new_non_inbox_file_both_stop_the_run(self):
        (self.mem / "state.md").unlink()
        self.put("topics/new.md", "# New\n")
        code, data, _ = self.run_check("--apply")
        self.assertEqual(code, 2)
        self.assertEqual(data["stale"]["removed"], ["state.md"])
        self.assertEqual(data["stale"]["added"], ["topics/new.md"])

    def test_a_note_written_after_changes_does_not_stop_the_run(self):
        self.put("inbox/20261118-130000-late.md", note())
        code, data, _ = self.run_check("--apply")
        self.assertEqual(code, 0, data)

    def test_an_edit_to_a_recorded_note_stops_the_run(self):
        self.put("inbox/20261118-101010-a.md", note())
        changes(self.repo)
        self.put("inbox/20261118-101010-a.md", note(body="Rewritten."))
        code, data, _ = self.run_check()
        self.assertEqual(code, 2)
        self.assertEqual(data["stale"]["changed"], ["inbox/20261118-101010-a.md"])


class IdTest(CheckBase):
    def test_duplicate_ids_fail(self):
        stage(self.repo, "decisions.md", "# Decisions\n\n" + decision("D001") + decision("D001"))
        code, data, _ = self.run_check("--apply")
        self.assertEqual(code, 1)
        self.assertIn("id", checks(data))
        self.assertIn("duplicate ID D001", data["errors"][0]["message"])
        self.assertFalse((self.mem / "decisions.md").exists())

    def test_an_id_repeated_between_the_active_file_and_the_archive_fails(self):
        self.put("decisions.md", "# Decisions\n\n" + decision("D001"))
        changes(self.repo)
        stage(self.repo, "archive/decisions.md", "# Archive\n\n" + decision("D001", "reversed"))
        code, data, _ = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("duplicate ID D001", data["errors"][0]["message"])

    def test_malformed_ids_fail(self):
        stage(self.repo, "decisions.md", "# Decisions\n\n" + decision("D12") + decision("D-12") + decision("D12x"))
        code, data, _ = self.run_check()
        self.assertEqual(code, 1)
        self.assertEqual(len([e for e in data["errors"] if "malformed" in e["message"]]), 3)

    def test_a_lesson_in_the_decisions_file_fails(self):
        stage(self.repo, "decisions.md", "# Decisions\n\n" + decision("L001"))
        code, data, _ = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("does not belong", data["errors"][0]["message"])

    def test_ordinary_headings_are_not_ids(self):
        stage(self.repo, "decisions.md", "# Decisions\n\n## Decisions to revisit\n\n## Later\n\n" + decision("D001"))
        code, _, _ = self.run_check()
        self.assertEqual(code, 0)

    def test_ids_inside_code_fences_are_ignored(self):
        stage(self.repo, "decisions.md", "# Decisions\n\n```markdown\n## D001 Example\n```\n\n" + decision("D001"))
        code, _, _ = self.run_check()
        self.assertEqual(code, 0)


class LinkTest(CheckBase):
    def test_a_broken_relative_link_fails(self):
        stage(self.repo, "topics/queue.md", "# Queue\n\nSee [the guide](../docs/guide.md).\n")
        code, data, _ = self.run_check("--apply")
        self.assertEqual(code, 1)
        self.assertEqual(checks(data), {"link"})
        self.assertEqual(data["errors"][0]["line"], 3)
        self.assertFalse((self.mem / "topics" / "queue.md").exists())

    def test_links_to_staged_files_files_outside_memory_and_urls_pass(self):
        write(self.repo, "docs/guide.md", "# Guide\n")
        stage(self.repo, "MEMORY.md", "# Memory\n\n- [queue](topics/queue.md) retries\n- [site](https://example.com/x)\n- [guide](../../docs/guide.md#top)\n- [here](#read-first)\n")
        stage(self.repo, "topics/queue.md", "# Queue\n\nBack to [memory](../MEMORY.md) and `[not](a-link.md)`.\n")
        code, data, _ = self.run_check()
        self.assertEqual(code, 0, data)


class SupersedeTest(CheckBase):
    def test_a_missing_supersede_target_fails(self):
        stage(self.repo, "decisions.md", "# Decisions\n\n" + decision("D001", "superseded by D009"))
        code, data, _ = self.run_check()
        self.assertEqual(code, 1)
        self.assertEqual(checks(data), {"supersede"})
        self.assertIn("D009", data["errors"][0]["message"])

    def test_superseded_with_no_replacement_named_fails(self):
        stage(self.repo, "decisions.md", "# Decisions\n\n" + decision("D001", "superseded"))
        code, data, _ = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("names no replacement", data["errors"][0]["message"])

    def test_a_replacement_in_the_active_file_satisfies_an_archived_entry(self):
        stage(self.repo, "decisions.md", "# Decisions\n\n" + decision("D009", extra="- Supersedes: D001 (archive/decisions.md)\n"))
        stage(self.repo, "archive/decisions.md", "# Archive\n\n" + decision("D001", "superseded by D009", "- Replaced by: D009 (../decisions.md)\n"))
        code, data, _ = self.run_check()
        self.assertEqual(code, 0, data)
        self.assertEqual(data["warnings"], [])

    def test_a_replacement_that_does_not_link_back_is_a_warning(self):
        stage(self.repo, "decisions.md", "# Decisions\n\n" + decision("D009"))
        stage(self.repo, "archive/decisions.md", "# Archive\n\n" + decision("D001", "superseded by D009"))
        code, data, _ = self.run_check()
        self.assertEqual(code, 0)
        self.assertEqual(data["warnings"][0]["check"], "supersede")

    def test_a_partly_superseded_entry_names_the_replacement(self):
        stage(self.repo, "decisions.md", "# Decisions\n\n" + decision("D009") + decision("D001", "superseded by D009 for the retry policy, remainder accepted"))
        code, data, _ = self.run_check()
        self.assertEqual(code, 0, data)

    def test_other_status_words_pass_untouched(self):
        stage(self.repo, "decisions.md", "# Decisions\n\n" + decision("D001", "reversed") + decision("D002", "active") + decision("D003", "**active** until launch"))
        code, _, _ = self.run_check()
        self.assertEqual(code, 0)


class SecretTest(CheckBase):
    def planted(self):
        return {
            "AWS access key": "AKIA" + "IOSFODNN7EXAMPLE",
            "private key": "-----BEGIN RSA " + "PRIVATE KEY-----",
            "password in URL": "postgres://admin:" + "hunter2hunter2@db.internal/app",
            "GitHub token": "ghp_" + "a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q7R8",
            "credential assignment": "api_key = " + "Zx9Qw3Er5Ty7Ui1Op2As4Df6",
        }

    def test_each_planted_secret_fails_without_echoing_the_value(self):
        for kind, secret in self.planted().items():
            with self.subTest(kind=kind):
                stage(self.repo, "topics/ops.md", f"# Ops\n\nNotes.\n{secret}\n")
                code, data, _ = self.run_check("--apply")
                self.assertEqual(code, 1)
                self.assertEqual(checks(data), {"secret"})
                self.assertEqual(data["errors"][0]["line"], 4)
                self.assertIn(kind, data["errors"][0]["message"])
                self.assertNotIn(secret, json.dumps(data))
                self.assertFalse((self.mem / "topics" / "ops.md").exists())

    def test_a_secret_in_an_inbox_note_stops_the_update(self):
        self.put("inbox/20261118-101010-leak.md", note(body="Use " + "AKIA" + "IOSFODNN7EXAMPLE for the bucket."))
        changes(self.repo)
        code, data, _ = self.run_check("--apply")
        self.assertEqual(code, 1)
        self.assertEqual(data["errors"][0]["file"], "inbox/20261118-101010-leak.md")

    def test_placeholders_and_prose_are_not_secrets(self):
        text = (
            "# Ops\n\nSet `DB_URL` to postgres://user:${DB_PASSWORD}@host/db.\n"
            "The token rotates weekly. A password manager holds the password.\n"
            "Skill names such as sk-learn are fine, and so is token: refresh-flow-description.\n"
        )
        stage(self.repo, "topics/ops.md", text)
        code, data, _ = self.run_check()
        self.assertEqual(code, 0, data)


class SizeTest(CheckBase):
    def test_size_limits_are_reported_without_failing(self):
        stage(self.repo, "state.md", "# State\n" + "line\n" * 120)
        stage(self.repo, "topics/big.md", "# Big\n" + "line\n" * 200)
        code, data, _ = self.run_check("--apply")
        self.assertEqual(code, 0)
        sizes = {w["file"]: (w["lines"], w["limit"]) for w in data["warnings"] if w["check"] == "size"}
        self.assertEqual(sizes["state.md"], (121, 80))
        self.assertEqual(sizes["topics/big.md"], (201, 150))
        self.assertTrue((self.mem / "topics" / "big.md").exists())

    def test_a_file_under_its_limit_has_no_warning(self):
        stage(self.repo, "state.md", "# State\n" + "line\n" * 70)
        code, data, _ = self.run_check()
        self.assertEqual((code, data["warnings"]), (0, []))


class StageSafetyTest(CheckBase):
    def test_staged_inbox_files_and_escapes_are_rejected(self):
        stage(self.repo, "inbox/20261118-101010-new.md", note())
        code, data, _ = self.run_check("--apply")
        self.assertEqual(code, 1)
        self.assertEqual(checks(data), {"stage"})
        self.assertFalse((self.mem / "inbox" / "20261118-101010-new.md").exists())


if __name__ == "__main__":
    unittest.main()
