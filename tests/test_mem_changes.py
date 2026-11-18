import json
import os
import unittest

from test_mem_support import (
    RepoCase, SKILL, changes, check, commit, git, note, stage, write,
)


class FreshCheckpointTest(RepoCase):
    def test_nothing_new_on_a_fresh_checkpoint(self):
        code, data, _ = changes(self.repo)
        self.assertEqual(code, 10)
        self.assertFalse(data["work"])
        self.assertTrue(data["fresh_checkpoint"])
        self.assertEqual(data["inbox"], [])
        self.assertEqual(data["commits"]["total"], 0)

    def test_it_records_a_hash_for_every_memory_file(self):
        data = self.start_run()
        self.assertEqual(data["files_recorded"], 3)
        run = json.loads((self.mem / ".state" / "runs" / data["run_id"] / "run.json").read_text())
        self.assertEqual(set(run["hashes"]), {"MEMORY.md", ".gitignore", "state.md"})
        self.assertEqual(run["inbox"], [])

    def test_commits_before_the_first_run_are_not_listed(self):
        commit(self.repo, "src/old.py", "x = 1\n", "old work")
        code, data, _ = changes(self.repo)
        self.assertEqual(code, 10)
        self.assertEqual(data["commits"]["total"], 0)

    def test_init_records_the_starting_point_once(self):
        _, first, _ = changes(self.repo, "--init")
        self.assertTrue(first["checkpoint_created"])
        commit(self.repo, "src/a.py", "x = 1\n", "add a")
        _, second, _ = changes(self.repo, "--init")
        self.assertFalse(second["checkpoint_created"])
        code, data, _ = changes(self.repo)
        self.assertEqual(code, 0)
        self.assertEqual(data["commits"]["total"], 1)

    def test_missing_memory_folder_is_an_error(self):
        other = self.tmp / "other"
        other.mkdir()
        git(other, "init", "-q")
        code, _, err = changes(other)
        self.assertEqual(code, 1)
        self.assertIn("mem-setup", err)


class DetectionTest(RepoCase):
    def test_inbox_note_is_detected(self):
        write(self.repo, ".agents/memory/inbox/20261118-101010-retry.md", note("decision", source="branch x"))
        code, data, _ = changes(self.repo)
        self.assertEqual(code, 0)
        self.assertEqual(len(data["inbox"]), 1)
        item = data["inbox"][0]
        self.assertEqual(item["file"], "inbox/20261118-101010-retry.md")
        self.assertEqual(item["kind"], "decision")
        self.assertEqual(item["source"], "branch x")
        self.assertNotIn("problems", item)

    def test_malformed_note_is_reported_not_hidden(self):
        write(self.repo, ".agents/memory/inbox/20261118-101010-bad.md", "no front matter here\n")
        write(self.repo, ".agents/memory/inbox/TEMPLATE.md", note())
        _, data, _ = changes(self.repo)
        self.assertEqual([i["file"] for i in data["inbox"]], ["inbox/20261118-101010-bad.md"])
        self.assertIn("missing front matter", data["inbox"][0]["problems"])

    def test_commit_is_detected(self):
        changes(self.repo, "--init")
        commit(self.repo, "src/app.py", "print(1)\n", "add app")
        code, data, _ = changes(self.repo)
        self.assertEqual(code, 0)
        self.assertEqual(data["commits"]["total"], 1)
        self.assertEqual(data["commits"]["shown"][0]["subject"], "add app")
        self.assertEqual(data["files"], {"dependency": [], "config": [], "ci": []})

    def test_commits_touching_only_memory_are_not_new_work(self):
        changes(self.repo, "--init")
        commit(self.repo, ".agents/memory/state.md", "# State\n\nChanged.\n", "update memory")
        code, data, _ = changes(self.repo)
        self.assertEqual(code, 10)
        self.assertEqual(data["commits"]["total"], 0)

    def test_dependency_config_and_ci_changes_are_detected(self):
        changes(self.repo, "--init")
        write(self.repo, "package.json", "{}\n")
        write(self.repo, "tsconfig.json", "{}\n")
        write(self.repo, ".github/workflows/ci.yml", "name: ci\n")
        write(self.repo, "src/app.py", "print(1)\n")
        commit(self.repo, "justfile", "default:\n  echo hi\n", "tooling")
        code, data, _ = changes(self.repo)
        self.assertEqual(code, 0)
        self.assertEqual(data["files"]["dependency"], ["package.json"])
        self.assertEqual(sorted(data["files"]["config"]), ["justfile", "tsconfig.json"])
        self.assertEqual(data["files"]["ci"], [".github/workflows/ci.yml"])

    def test_rewritten_history_falls_back_to_the_common_ancestor(self):
        first = commit(self.repo, "src/a.py", "a\n", "a")
        changes(self.repo, "--init")
        commit(self.repo, "src/b.py", "b\n", "b")
        changes(self.repo)
        check(self.repo, "--apply")
        changes(self.repo, "--ack")
        git(self.repo, "reset", "-q", "--hard", first)
        commit(self.repo, "src/c.py", "c\n", "c")
        code, data, _ = changes(self.repo)
        self.assertEqual(code, 0)
        self.assertTrue(data["history_rewritten"])
        self.assertEqual([c["subject"] for c in data["commits"]["shown"]], ["c"])


class WorktreeTest(RepoCase):
    def test_a_linked_worktree_resolves_to_the_main_checkout(self):
        wt = self.tmp / "wt"
        git(self.repo, "worktree", "add", "-q", "-b", "feature", str(wt))
        self.assertTrue((wt / ".agents" / "memory" / "MEMORY.md").exists())
        write(self.repo, ".agents/memory/inbox/20261118-101010-from-main.md", note())
        code, data, _ = changes(wt)
        self.assertEqual(code, 0)
        self.assertEqual(os.path.realpath(data["memory_root"]), str(self.mem))
        self.assertEqual(os.path.realpath(data["main_checkout"]), str(self.repo))
        self.assertEqual([i["file"] for i in data["inbox"]], ["inbox/20261118-101010-from-main.md"])
        self.assertTrue((self.mem / ".state" / "runs" / data["run_id"] / "run.json").exists())
        self.assertFalse((wt / ".agents" / "memory" / ".state").exists())

    def test_the_head_comes_from_the_main_checkout(self):
        wt = self.tmp / "wt"
        git(self.repo, "worktree", "add", "-q", "-b", "feature", str(wt))
        changes(self.repo, "--init")
        commit(wt, "src/feature.py", "x\n", "feature work")
        code, data, _ = changes(wt)
        self.assertEqual(code, 10)
        self.assertEqual(data["head"], git(self.repo, "rev-parse", "HEAD"))


class AckTest(RepoCase):
    def folded_run(self):
        write(self.repo, ".agents/memory/inbox/20261118-101010-a.md", note("decision"))
        changes(self.repo)
        stage(self.repo, "state.md", "# State\n\nFolded the note.\n")
        code, data, _ = check(self.repo, "--apply")
        self.assertEqual(code, 0, data)

    def test_ack_deletes_only_recorded_notes_and_moves_the_checkpoint(self):
        commit(self.repo, "src/a.py", "a\n", "a")
        write(self.repo, ".agents/memory/inbox/20261118-101010-a.md", note("decision"))
        _, run_data, _ = changes(self.repo)
        stage(self.repo, "state.md", "# State\n\nFolded the note.\n")
        self.assertEqual(check(self.repo, "--apply")[0], 0)
        write(self.repo, ".agents/memory/inbox/20261118-120000-mid-run.md", note("lesson"))

        code, data, _ = changes(self.repo, "--ack")
        self.assertEqual(code, 0)
        self.assertEqual(data["deleted_notes"], ["inbox/20261118-101010-a.md"])
        self.assertFalse((self.mem / "inbox" / "20261118-101010-a.md").exists())
        self.assertTrue((self.mem / "inbox" / "20261118-120000-mid-run.md").exists())

        checkpoint = json.loads((self.mem / ".state" / "checkpoint.json").read_text())
        self.assertEqual(checkpoint["head"], run_data["head"])
        self.assertEqual(checkpoint["head"], git(self.repo, "rev-parse", "HEAD"))
        self.assertEqual((self.mem / "state.md").read_text(), "# State\n\nFolded the note.\n")
        self.assertRegex((self.mem / "MEMORY.md").read_text(), r"(?m)^Last update: \d{4}-\d{2}-\d{2}, head [0-9a-f]{7}$")

    def test_a_second_run_after_ack_finds_nothing_new(self):
        self.folded_run()
        self.assertEqual(changes(self.repo, "--ack")[0], 0)
        code, data, _ = changes(self.repo)
        self.assertEqual(code, 10)
        self.assertFalse(data["work"])
        self.assertFalse(data["fresh_checkpoint"])

    def test_the_note_written_mid_run_is_the_only_thing_left(self):
        self.folded_run()
        write(self.repo, ".agents/memory/inbox/20261118-120000-mid-run.md", note("lesson"))
        changes(self.repo, "--ack")
        code, data, _ = changes(self.repo)
        self.assertEqual(code, 0)
        self.assertEqual([i["file"] for i in data["inbox"]], ["inbox/20261118-120000-mid-run.md"])

    def test_ack_refuses_before_a_passing_check(self):
        write(self.repo, ".agents/memory/inbox/20261118-101010-a.md", note())
        changes(self.repo)
        code, _, err = changes(self.repo, "--ack")
        self.assertEqual(code, 1)
        self.assertIn("check.py", err)
        self.assertTrue((self.mem / "inbox" / "20261118-101010-a.md").exists())

    def test_ack_without_a_recorded_run_is_an_error(self):
        code, _, err = changes(self.repo, "--ack", "--run", "nope")
        self.assertEqual(code, 1)
        self.assertIn("no recorded run", err)

    def test_ack_keeps_a_note_edited_after_it_was_recorded(self):
        self.folded_run()
        path = self.mem / "inbox" / "20261118-101010-a.md"
        path.write_text(note(body="Edited later."))
        _, data, _ = changes(self.repo, "--ack")
        self.assertEqual(data["kept_notes"], ["inbox/20261118-101010-a.md"])
        self.assertTrue(path.exists())

    def test_ack_cannot_run_twice(self):
        self.folded_run()
        self.assertEqual(changes(self.repo, "--ack")[0], 0)
        self.assertEqual(changes(self.repo, "--ack")[0], 1)


class FailureLineTest(RepoCase):
    def test_fail_writes_the_line_and_keeps_the_first_date(self):
        changes(self.repo, "--fail", "check found a secret", env={"BSTACK_MEM_DATE": "2026-11-10"})
        text = (self.mem / "MEMORY.md").read_text()
        self.assertIn("Memory update failing since 2026-11-10: check found a secret", text)
        changes(self.repo, "--fail", "a memory file changed", env={"BSTACK_MEM_DATE": "2026-11-15"})
        lines = [l for l in (self.mem / "MEMORY.md").read_text().splitlines() if l.startswith("Memory update failing")]
        self.assertEqual(lines, ["Memory update failing since 2026-11-10: a memory file changed"])

    def test_the_next_success_clears_the_line(self):
        changes(self.repo, "--fail", "boom", env={"BSTACK_MEM_DATE": "2026-11-10"})
        write(self.repo, ".agents/memory/inbox/20261118-101010-a.md", note())
        changes(self.repo)
        self.assertEqual(check(self.repo, "--apply")[0], 0)
        _, data, _ = changes(self.repo, "--ack")
        self.assertTrue(data["cleared_failing_line"])
        text = (self.mem / "MEMORY.md").read_text()
        self.assertNotIn("failing", text)
        self.assertIn("Last update:", text)


class NoteSpecTest(unittest.TestCase):
    def test_every_example_in_the_spec_is_a_valid_note(self):
        import re
        import sys
        sys.path.insert(0, str(SKILL / "scripts"))
        import memlib

        spec = (SKILL / "references" / "inbox-note.md").read_text()
        examples = re.findall(r"```markdown\n(---\n.*?)```", spec, re.S)
        kinds = set()
        for example in examples:
            meta, body, problems = memlib.parse_note(example)
            self.assertEqual(problems, [], example)
            kinds.add(meta["kind"])
        self.assertEqual(kinds, set(memlib.NOTE_KINDS))


if __name__ == "__main__":
    unittest.main()
