"""Concurrent runs, baseline errors, promotion, unborn repositories, classifier and line endings."""

import contextlib
import io
import json
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

from test_mem_support import (
    GIT_ENV, RepoCase, SCRIPTS, changes, check, commit, git, mem_path, note, run_script, stage, write,
)

sys.path.insert(0, str(SCRIPTS))
import check as check_module  # noqa: E402
import changes as changes_module  # noqa: E402
import memlib  # noqa: E402

NO_WAIT = {"BSTACK_MEM_LOCK_WAIT": "0"}


def decision(ident):
    return f"## {ident} A choice\n\n- Date: 2026-11-18\n- Status: accepted\n- Choice: keep it.\n"


def runs_dir(case):
    return case.mem / ".state" / "runs"


class ConcurrentRunsTest(RepoCase):
    def collect(self):
        code, data, err = run_script("changes.py", self.repo)
        self.assertIn(code, (0, 10), err)
        return data

    def test_each_collect_gets_its_own_run_with_its_own_stage_dir(self):
        write(self.repo, ".agents/memory/inbox/20261118-101010-a.md", note())
        first = self.collect()
        before = (runs_dir(self) / first["run_id"] / "run.json").read_text()
        second = self.collect()
        self.assertNotEqual(first["run_id"], second["run_id"])
        self.assertNotEqual(first["stage_dir"], second["stage_dir"])
        self.assertEqual((runs_dir(self) / first["run_id"] / "run.json").read_text(), before)

    def test_a_collect_that_finds_nothing_does_not_reset_another_run(self):
        first = self.collect()
        stage(self.repo, "state.md", "# State\n\nFolded.\n", first["run_id"])
        self.assertEqual(run_script("check.py", self.repo, "--run", first["run_id"], "--apply")[0], 0)
        idle = self.collect()
        self.assertNotEqual(idle["run_id"], first["run_id"])
        code, data, err = run_script("changes.py", self.repo, "--ack", "--run", first["run_id"])
        self.assertEqual(code, 0, err)
        self.assertEqual(data["run_id"], first["run_id"])

    def test_a_run_started_before_another_sessions_edit_cannot_overwrite_it(self):
        write(self.repo, ".agents/memory/inbox/A.md", note(body="original note"))
        a = self.collect()
        write(self.repo, ".agents/memory/state.md", "manual edit B must keep\n")
        write(self.repo, ".agents/memory/inbox/B.md", note(body="new note A never read"))
        self.collect()
        stage(self.repo, "state.md", "A draft from the old state\n", a["run_id"])
        code, data, _ = run_script("check.py", self.repo, "--run", a["run_id"], "--apply")
        self.assertEqual(code, 2)
        self.assertEqual(data["stale"]["changed"], ["state.md"])
        self.assertEqual((self.mem / "state.md").read_text(), "manual edit B must keep\n")
        code, _, err = run_script("changes.py", self.repo, "--ack", "--run", a["run_id"])
        self.assertEqual(code, 1)
        self.assertIn("has not passed", err)
        self.assertTrue((self.mem / "inbox" / "B.md").exists())

    def test_a_note_another_run_already_folded_stops_the_second_run(self):
        write(self.repo, ".agents/memory/inbox/n.md", note())
        a = self.collect()
        b = self.collect()
        self.assertEqual(run_script("check.py", self.repo, "--run", b["run_id"], "--apply")[0], 0)
        self.assertEqual(run_script("changes.py", self.repo, "--ack", "--run", b["run_id"])[0], 0)
        code, data, _ = run_script("check.py", self.repo, "--run", a["run_id"], "--apply")
        self.assertEqual(code, 2)
        self.assertEqual(data["stale"]["removed"], ["inbox/n.md"])

    def test_a_run_that_acks_late_does_not_move_the_checkpoint_back(self):
        changes(self.repo, "--init")
        commit(self.repo, "src/a.py", "a\n", "a")
        a = self.collect()
        second = commit(self.repo, "src/b.py", "b\n", "b")
        b = self.collect()
        for data in (a, b):
            self.assertEqual(run_script("check.py", self.repo, "--run", data["run_id"], "--apply")[0], 0)
        self.assertEqual(run_script("changes.py", self.repo, "--ack", "--run", b["run_id"])[0], 0)
        _, acked, _ = run_script("changes.py", self.repo, "--ack", "--run", a["run_id"])
        self.assertFalse(acked["checkpoint_moved"])
        checkpoint = json.loads((self.mem / ".state" / "checkpoint.json").read_text())
        self.assertEqual(checkpoint["head"], second)

    def test_a_run_folder_is_removed_after_ack_fail_and_discard(self):
        a = self.collect()
        stage(self.repo, "state.md", "# State\n\nA.\n", a["run_id"])
        run_script("check.py", self.repo, "--run", a["run_id"], "--apply")
        run_script("changes.py", self.repo, "--ack", "--run", a["run_id"])
        self.assertFalse((runs_dir(self) / a["run_id"]).exists())

        b = self.collect()
        keep = self.collect()
        run_script("changes.py", self.repo, "--fail", "boom", "--run", b["run_id"])
        self.assertFalse((runs_dir(self) / b["run_id"]).exists())
        self.assertTrue((runs_dir(self) / keep["run_id"]).exists())

        run_script("changes.py", self.repo, "--discard", "--run", keep["run_id"])
        self.assertFalse((runs_dir(self) / keep["run_id"]).exists())

    def test_the_run_id_is_required_and_must_be_a_plain_name(self):
        self.collect()
        for args in (("--apply",), ("--run", "../..", "--apply"), ("--run", "nope")):
            with self.subTest(args=args):
                code, _, err = run_script("check.py", self.repo, *args)
                self.assertEqual(code, 1)
                self.assertTrue(err)
        for args in (("--ack",), ("--ack", "--run", "../x"), ("--discard",)):
            with self.subTest(args=args):
                self.assertEqual(run_script("changes.py", self.repo, *args)[0], 1)

    def test_apply_and_ack_wait_for_the_lock_and_report_it(self):
        a = self.collect()
        stage(self.repo, "state.md", "# State\n\nA.\n", a["run_id"])
        lock = self.mem / ".state" / "lock"
        lock.write_text("pid 1\n")
        code, _, err = run_script("check.py", self.repo, "--run", a["run_id"], "--apply", env=NO_WAIT)
        self.assertEqual(code, 1)
        self.assertIn("lock", err)
        self.assertEqual((self.mem / "state.md").read_text(), "# State\n\nNothing yet.\n")
        self.assertEqual(run_script("check.py", self.repo, "--run", a["run_id"])[0], 0)
        code, _, err = run_script("changes.py", self.repo, "--ack", "--run", a["run_id"], env=NO_WAIT)
        self.assertEqual(code, 1)
        self.assertIn("lock", err)
        lock.unlink()
        self.assertEqual(run_script("check.py", self.repo, "--run", a["run_id"], "--apply")[0], 0)
        self.assertFalse(lock.exists())

    def test_the_lock_is_created_exclusively(self):
        with memlib.lock(self.mem):
            with mock.patch.dict(os.environ, NO_WAIT):
                with self.assertRaises(memlib.MemError):
                    with memlib.lock(self.mem):
                        pass
        self.assertFalse((self.mem / ".state" / "lock").exists())


class BaselineErrorsTest(RepoCase):
    BROKEN = "# Topic\n\nSee [old](missing.md).\n"

    def run_with(self, live, staged):
        for rel, text in live.items():
            write(self.repo, f".agents/memory/{rel}", text)
        data = self.start_run()
        for rel, text in staged.items():
            stage(self.repo, rel, text)
        return check(self.repo, "--apply") + (data,)

    def test_an_error_the_memory_already_had_is_a_labelled_warning(self):
        code, data, _, _ = self.run_with({"topics/x.md": self.BROKEN}, {"state.md": "# State\n\nNew.\n"})
        self.assertEqual(code, 0, data)
        self.assertEqual(data["errors"], [])
        old = [w for w in data["warnings"] if w.get("pre_existing")]
        self.assertEqual([(w["check"], w["file"]) for w in old], [("link", "topics/x.md")])
        self.assertIn("pre-existing", old[0]["message"])
        self.assertEqual((self.mem / "state.md").read_text(), "# State\n\nNew.\n")

    def test_the_same_error_after_a_line_shift_is_still_old(self):
        shifted = "# Topic\n\nIntro.\nMore.\nSee [old](missing.md).\n"
        code, data, _, _ = self.run_with({"topics/x.md": self.BROKEN}, {"topics/x.md": shifted})
        self.assertEqual(code, 0, data)

    def test_a_new_error_still_fails_next_to_an_old_one(self):
        both = self.BROKEN + "And [fresh](gone.md).\n"
        code, data, _, _ = self.run_with({"topics/x.md": self.BROKEN}, {"topics/x.md": both})
        self.assertEqual(code, 1)
        self.assertEqual([e["message"] for e in data["errors"]], ["broken relative link gone.md"])

    def test_a_second_copy_of_an_old_error_is_new(self):
        twice = self.BROKEN + "Again [old](missing.md).\n"
        code, data, _, _ = self.run_with({"topics/x.md": self.BROKEN}, {"topics/x.md": twice})
        self.assertEqual(code, 1)

    def test_a_secret_in_live_memory_always_fails(self):
        key = "AKIA" + "IOSFODNN7EXAMPLE"
        code, data, _, _ = self.run_with({"topics/x.md": f"# T\n\n{key}\n"}, {"state.md": "# State\n\nNew.\n"})
        self.assertEqual(code, 1)
        self.assertEqual({e["check"] for e in data["errors"]}, {"secret"})

    def test_an_old_duplicate_id_stays_old_when_its_line_moves(self):
        live = {
            "decisions.md": "# D\n\n" + decision("D001"),
            "archive/decisions.md": "# A\n\n" + decision("D001"),
        }
        moved = "# D\n\nA new intro line.\n\n" + decision("D001")
        code, data, _, _ = self.run_with(live, {"decisions.md": moved})
        self.assertEqual(code, 0, data)

    def test_old_duplicate_ids_do_not_block_updates(self):
        live = {"decisions.md": "# D\n\n" + decision("D001") + decision("D001")}
        code, data, _, _ = self.run_with(live, {"state.md": "# State\n\nNew.\n"})
        self.assertEqual(code, 0, data)
        self.assertTrue(any(w.get("pre_existing") and w["check"] == "id" for w in data["warnings"]))


class InboxLinkTest(RepoCase):
    def test_a_staged_link_into_the_inbox_fails(self):
        write(self.repo, ".agents/memory/inbox/20261118-101010-a.md", note())
        self.start_run()
        stage(self.repo, "state.md", "# State\n\nSee [evidence](inbox/20261118-101010-a.md).\n")
        stage(self.repo, "topics/t.md", "# T\n\n[n](../inbox/20261118-101010-a.md#top)\n")
        code, data, _ = check(self.repo, "--apply")
        self.assertEqual(code, 1)
        self.assertEqual(sorted(e["file"] for e in data["errors"]), ["state.md", "topics/t.md"])
        self.assertIn("inbox/", data["errors"][0]["message"])
        self.assertEqual((self.mem / "state.md").read_text(), "# State\n\nNothing yet.\n")

    def test_a_link_between_inbox_notes_is_left_alone(self):
        write(self.repo, ".agents/memory/inbox/20261118-101010-a.md", note())
        write(self.repo, ".agents/memory/inbox/20261118-101011-b.md", note(body="Follows [a](20261118-101010-a.md)."))
        self.start_run()
        self.assertEqual(check(self.repo, "--apply")[0], 0)

    def test_an_old_link_into_the_inbox_follows_the_baseline_rule(self):
        write(self.repo, ".agents/memory/topics/t.md", "# T\n\n[n](../inbox/x.md)\n")
        self.start_run()
        stage(self.repo, "state.md", "# State\n\nNew.\n")
        code, data, _ = check(self.repo, "--apply")
        self.assertEqual(code, 0, data)
        self.assertTrue(any(w.get("pre_existing") and "inbox/" in w["message"] for w in data["warnings"]))


class RecordedNotesTest(RepoCase):
    def collect(self):
        return changes(self.repo)[1]

    def test_a_note_that_arrived_after_collection_is_not_checked(self):
        self.collect()
        write(self.repo, ".agents/memory/inbox/20261118-130000-late.md", note(body="[draft](missing.md)"))
        code, data, _ = check(self.repo, "--apply")
        self.assertEqual(code, 0, data)
        self.assertEqual(data["warnings"], [])

    def test_a_secret_in_a_note_that_arrived_later_is_not_this_runs_problem(self):
        self.collect()
        write(self.repo, ".agents/memory/inbox/20261118-130000-late.md", note(body="Use " + "AKIA" + "IOSFODNN7EXAMPLE"))
        self.assertEqual(check(self.repo, "--apply")[0], 0)

    def test_ack_keeps_and_reports_a_note_that_collect_called_malformed(self):
        write(self.repo, ".agents/memory/inbox/bad.md", "forgot the front matter\n")
        write(self.repo, ".agents/memory/inbox/good.md", note())
        data = self.collect()
        self.assertEqual([i["file"] for i in data["inbox"] if i.get("problems")], ["inbox/bad.md"])
        self.assertEqual(check(self.repo, "--apply")[0], 0)
        code, acked, _ = changes(self.repo, "--ack")
        self.assertEqual(code, 0)
        self.assertEqual(acked["deleted_notes"], ["inbox/good.md"])
        self.assertEqual(acked["malformed_notes"], ["inbox/bad.md"])
        self.assertIn("inbox/bad.md", acked["kept_notes"])
        self.assertTrue((self.mem / "inbox" / "bad.md").exists())
        self.assertFalse((self.mem / "inbox" / "good.md").exists())


class PromotionTest(RepoCase):
    def test_a_file_in_the_way_of_a_staged_folder_fails_before_any_write(self):
        write(self.repo, ".agents/memory/topics", "a file where a folder should go\n")
        self.start_run()
        stage(self.repo, "state.md", "# State\n\nNew.\n")
        stage(self.repo, "topics/new.md", "# New\n")
        code, data, _ = check(self.repo, "--apply")
        self.assertEqual(code, 1)
        self.assertEqual([(e["check"], e["file"]) for e in data["errors"]], [("promote", "topics/new.md")])
        self.assertEqual(data["applied"], [])
        self.assertEqual((self.mem / "state.md").read_text(), "# State\n\nNothing yet.\n")
        self.assertEqual((self.mem / "topics").read_text(), "a file where a folder should go\n")

    def test_the_conflict_is_reported_without_apply(self):
        write(self.repo, ".agents/memory/topics", "a file\n")
        self.start_run()
        stage(self.repo, "topics/new.md", "# New\n")
        code, data, _ = check(self.repo)
        self.assertEqual((code, data["errors"][0]["check"]), (1, "promote"))

    def test_a_folder_in_the_way_of_a_staged_file_fails_before_any_write(self):
        write(self.repo, ".agents/memory/topics/a.md", "# A\n")
        self.start_run()
        stage(self.repo, "state.md", "# State\n\nNew.\n")
        stage(self.repo, "topics", "now a file\n")
        code, data, _ = check(self.repo, "--apply")
        self.assertEqual(code, 1)
        self.assertEqual(data["errors"][0]["check"], "promote")
        self.assertEqual((self.mem / "state.md").read_text(), "# State\n\nNothing yet.\n")

    def test_a_write_that_fails_midway_restores_what_was_promoted(self):
        write(self.repo, ".agents/memory/topics/old.md", "# Old\n")
        data = self.start_run()
        stage(self.repo, "decisions.md", "# Decisions\n")
        stage(self.repo, "state.md", "# State\n\nNew.\n")
        stage(self.repo, "topics/fresh/new.md", "# New\n")
        real = os.replace
        calls = []

        def flaky(src, dst):
            calls.append(dst)
            if len(calls) == 3:
                raise OSError("disk full")
            return real(src, dst)

        out = io.StringIO()
        with mock.patch.object(check_module.os, "replace", flaky), contextlib.redirect_stdout(out):
            code = check_module.run(self.repo, data["run_id"], True)
        report = json.loads(out.getvalue())
        self.assertEqual(code, 1)
        self.assertFalse(report["ok"])
        self.assertEqual(report["errors"][0]["check"], "promote")
        self.assertEqual(report["errors"][0]["file"], "topics/fresh/new.md")
        self.assertEqual(report["applied"], [])
        self.assertEqual((self.mem / "state.md").read_text(), "# State\n\nNothing yet.\n")
        self.assertFalse((self.mem / "decisions.md").exists())
        self.assertFalse((self.mem / "topics" / "fresh").exists())
        self.assertEqual([p.name for p in self.mem.rglob("*.tmp")], [])
        stage_dir = Path(data["stage_dir"])
        self.assertTrue((stage_dir / "state.md").exists())
        run = json.loads((runs_dir(self) / data["run_id"] / "run.json").read_text())
        self.assertFalse(run["applied"])


def unborn_repo(tmp):
    repo = Path(tmp) / "unborn"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    write(repo, ".agents/memory/MEMORY.md", "# Memory\n")
    write(repo, ".agents/memory/.gitignore", ".state/\n")
    return repo


class TempNameTest(RepoCase):
    def test_promotion_leaves_a_live_file_named_like_the_old_temp_name(self):
        write(self.repo, ".agents/memory/state.md.tmp", "independent file\n")
        self.start_run()
        stage(self.repo, "state.md", "# State\n\nNew.\n")
        self.assertEqual(check(self.repo, "--apply")[0], 0)
        self.assertEqual((self.mem / "state.md.tmp").read_text(), "independent file\n")
        self.assertEqual((self.mem / "state.md").read_text(), "# State\n\nNew.\n")

    def test_the_memory_md_writer_leaves_a_live_file_named_like_the_old_temp_name(self):
        write(self.repo, ".agents/memory/MEMORY.md.tmp", "independent file\n")
        write(self.repo, ".agents/memory/inbox/20261118-101010-a.md", note())
        self.start_run()
        self.assertEqual(check(self.repo, "--apply")[0], 0)
        self.assertEqual(changes(self.repo, "--ack")[0], 0)
        self.assertEqual((self.mem / "MEMORY.md.tmp").read_text(), "independent file\n")
        self.assertIn("Last update:", (self.mem / "MEMORY.md").read_text())

    def test_a_promoted_file_gets_the_normal_mode_not_the_temp_files(self):
        self.start_run()
        stage(self.repo, "topics/new.md", "# New\n")
        self.assertEqual(check(self.repo, "--apply")[0], 0)
        umask = os.umask(0)
        os.umask(umask)
        self.assertEqual((self.mem / "topics" / "new.md").stat().st_mode & 0o777, 0o666 & ~umask)

    def test_no_temp_file_is_left_behind(self):
        write(self.repo, ".agents/memory/inbox/20261118-101010-a.md", note())
        self.start_run()
        stage(self.repo, "state.md", "# State\n\nNew.\n")
        check(self.repo, "--apply")
        changes(self.repo, "--ack")
        self.assertEqual([p.name for p in self.mem.rglob("*.tmp")], [])


class MarkerFailureTest(RepoCase):
    def test_a_failed_run_marker_restores_the_files_and_keeps_the_stage(self):
        data = self.start_run()
        stage(self.repo, "state.md", "# State\n\nNew.\n")
        stage(self.repo, "topics/new.md", "# New\n")
        out = io.StringIO()
        with mock.patch.object(memlib, "write_json", side_effect=OSError("disk full")), contextlib.redirect_stdout(out):
            code = check_module.run(self.repo, data["run_id"], True)
        report = json.loads(out.getvalue())
        self.assertEqual(code, 1)
        self.assertEqual(report["error_kind"], "runtime")
        self.assertEqual(report["errors"][0]["check"], "promote")
        self.assertEqual((self.mem / "state.md").read_text(), "# State\n\nNothing yet.\n")
        self.assertFalse((self.mem / "topics").exists())
        self.assertTrue(Path(data["stage_dir"], "state.md").exists())
        run = json.loads((runs_dir(self) / data["run_id"] / "run.json").read_text())
        self.assertFalse(run["applied"])
        self.assertEqual(changes(self.repo, "--ack")[0], 1)
        self.assertEqual(check(self.repo, "--apply")[0], 0)
        self.assertEqual(changes(self.repo, "--ack")[0], 0)


class InboxSnapshotTest(RepoCase):
    def test_a_note_that_arrives_during_collect_is_never_listed_without_its_digest(self):
        write(self.repo, ".agents/memory/inbox/old.md", note())
        real = memlib.memory_files

        def late(mem):
            files = real(mem)
            write(self.repo, ".agents/memory/inbox/late.md", note(body="arrived mid-collect"))
            return files

        out = io.StringIO()
        with mock.patch.object(memlib, "memory_files", late), contextlib.redirect_stdout(out):
            changes_module.run_collect(self.repo)
        data = json.loads(out.getvalue())
        run = json.loads((runs_dir(self) / data["run_id"] / "run.json").read_text())
        self.assertEqual(run["inbox"], ["inbox/old.md"])
        self.assertEqual([i["file"] for i in data["inbox"]], ["inbox/old.md"])
        for rel in run["inbox"]:
            self.assertIn(rel, run["hashes"])
        self.assertEqual(run["hashes"]["inbox/old.md"], memlib.sha256(self.mem / "inbox" / "old.md"))

    def test_the_digest_and_the_metadata_come_from_the_same_read(self):
        path = write(self.repo, ".agents/memory/inbox/old.md", note(kind="decision"))
        real = memlib.parse_note

        def edit_then_parse(text):
            path.write_text(note(kind="lesson", body="changed after the read"))
            return real(text)

        out = io.StringIO()
        with mock.patch.object(memlib, "parse_note", edit_then_parse), contextlib.redirect_stdout(out):
            changes_module.run_collect(self.repo)
        data = json.loads(out.getvalue())
        self.assertEqual(data["inbox"][0]["kind"], "decision")
        run = json.loads((runs_dir(self) / data["run_id"] / "run.json").read_text())
        stage(self.repo, "state.md", "# State\n\nFolded.\n", data["run_id"])
        self.assertEqual(run_script("check.py", self.repo, "--run", data["run_id"])[0], 2)


class DoomedNoteLinkTest(RepoCase):
    def collect_with_note(self, live_state=None):
        write(self.repo, ".agents/memory/inbox/n.md", note())
        if live_state is not None:
            write(self.repo, ".agents/memory/state.md", live_state)
        return self.start_run()

    def test_an_absolute_link_to_a_note_the_ack_deletes_fails(self):
        self.collect_with_note()
        stage(self.repo, "state.md", f"# State\n\n[n]({self.mem / 'inbox' / 'n.md'})\n")
        code, data, _ = check(self.repo, "--apply")
        self.assertEqual(code, 1)
        self.assertEqual([e["check"] for e in data["errors"]], ["inbox-link"])

    def test_an_existing_relative_link_to_a_doomed_note_fails_instead_of_warning(self):
        self.collect_with_note(live_state="# State\n\n[n](inbox/n.md)\n")
        stage(self.repo, "topics/t.md", "# T\n")
        code, data, _ = check(self.repo, "--apply")
        self.assertEqual(code, 1)
        self.assertEqual([e["check"] for e in data["errors"]], ["inbox-link"])
        self.assertEqual(data["errors"][0]["file"], "state.md")

    def test_rewriting_the_link_lets_the_run_through(self):
        self.collect_with_note(live_state="# State\n\n[n](inbox/n.md)\n")
        stage(self.repo, "state.md", "# State\n\nEvidence: commit abc123.\n")
        self.assertEqual(check(self.repo, "--apply")[0], 0)
        self.assertEqual(changes(self.repo, "--ack")[0], 0)

    def test_a_link_to_a_note_this_run_keeps_follows_the_baseline_rule(self):
        write(self.repo, ".agents/memory/inbox/bad.md", "no front matter\n")
        self.start_run()
        stage(self.repo, "state.md", "# State\n\n[b](inbox/bad.md)\n")
        code, data, _ = check(self.repo, "--apply")
        self.assertEqual((code, data["errors"][0]["check"]), (1, "link"))


class LastUpdateHeadTest(RepoCase):
    def test_an_older_ack_writes_the_checkpoints_head_not_its_own(self):
        changes(self.repo, "--init")
        commit(self.repo, "src/a.py", "a\n", "a")
        code, a, _ = run_script("changes.py", self.repo)
        newer = commit(self.repo, "src/b.py", "b\n", "b")
        code, b, _ = run_script("changes.py", self.repo)
        for data in (a, b):
            self.assertEqual(run_script("check.py", self.repo, "--run", data["run_id"], "--apply")[0], 0)
        run_script("changes.py", self.repo, "--ack", "--run", b["run_id"])
        run_script("changes.py", self.repo, "--ack", "--run", a["run_id"])
        self.assertRegex((self.mem / "MEMORY.md").read_text(), rf"(?m)^Last update: \d{{4}}-\d{{2}}-\d{{2}}, head {newer[:7]}$")


class ErrorKindTest(RepoCase):
    def test_staged_problems_stale_lock_and_runtime_errors_are_told_apart(self):
        data = self.start_run()
        stage(self.repo, "state.md", "[bad](missing.md)\n")
        code, out, _ = check(self.repo, "--apply")
        self.assertEqual((code, out["error_kind"]), (1, "staged"))

        write(self.repo, ".agents/memory/state.md", "edited elsewhere\n")
        code, out, _ = check(self.repo)
        self.assertEqual((code, out["error_kind"]), (2, "stale"))

        (self.mem / ".state" / "lock").write_text("pid 4242 since now\n")
        code, out, err = run_script("check.py", self.repo, "--run", data["run_id"], "--apply", env=NO_WAIT)
        self.assertEqual((code, out["error_kind"]), (1, "lock"))
        self.assertEqual(out["holder"], "pid 4242 since now")
        self.assertTrue(out["path"].endswith(".state/lock"))
        self.assertIn("lock", err)
        code, out, _ = run_script("changes.py", self.repo, "--ack", "--run", data["run_id"], env=NO_WAIT)
        self.assertEqual((code, out["error_kind"]), (1, "lock"))
        (self.mem / ".state" / "lock").unlink()

        code, out, _ = run_script("check.py", self.repo, "--run", "nope")
        self.assertEqual((code, out["error_kind"]), (1, "runtime"))


class UnbornRepositoryTest(RepoCase):
    def setUp(self):
        super().setUp()
        self.repo = unborn_repo(self.tmp)
        self.mem = self.repo / ".agents" / "memory"

    def test_the_first_commits_are_seen_after_init_on_an_empty_history(self):
        _, init, _ = changes(self.repo, "--init")
        self.assertTrue(init["checkpoint_created"])
        self.assertIsNone(json.loads((self.mem / ".state" / "checkpoint.json").read_text())["head"])
        code, data, _ = changes(self.repo)
        self.assertEqual(code, 10)

        write(self.repo, "package.json", "{}\n")
        commit(self.repo, "src/a.py", "a\n", "first")
        commit(self.repo, "src/b.py", "b\n", "second")
        code, data, _ = changes(self.repo)
        self.assertEqual(code, 0)
        self.assertEqual(data["commits"]["total"], 2)
        self.assertEqual([c["subject"] for c in data["commits"]["shown"]], ["second", "first"])
        self.assertEqual(data["files"]["dependency"], ["package.json"])
        self.assertFalse(data["fresh_checkpoint"])

        self.assertEqual(check(self.repo, "--apply")[0], 0)
        self.assertEqual(changes(self.repo, "--ack")[0], 0)
        code, data, _ = changes(self.repo)
        self.assertEqual(code, 10)

    def test_without_init_the_first_collect_is_still_a_fresh_checkpoint(self):
        commit(self.repo, "src/a.py", "a\n", "first")
        code, data, _ = changes(self.repo)
        self.assertEqual(code, 10)
        self.assertTrue(data["fresh_checkpoint"])


class ClassifierTest(RepoCase):
    def test_unicode_paths_are_classified(self):
        changes(self.repo, "--init")
        commit(self.repo, "café/package.json", "{}\n", "unicode manifest")
        _, data, _ = changes(self.repo)
        self.assertEqual(data["files"]["dependency"], ["café/package.json"])

    def test_a_ci_file_renamed_out_of_its_folder_is_reported(self):
        commit(self.repo, ".github/workflows/a.yml", "name: a\n", "add workflow")
        changes(self.repo, "--init")
        git(self.repo, "mv", ".github/workflows/a.yml", "workflow.yml")
        git(self.repo, "commit", "-q", "-m", "move workflow")
        _, data, _ = changes(self.repo)
        self.assertEqual(data["files"]["ci"], [".github/workflows/a.yml"])

    def test_a_manifest_renamed_away_is_reported_on_both_sides(self):
        commit(self.repo, "package.json", "{\n  \"name\": \"x\"\n}\n", "add manifest")
        changes(self.repo, "--init")
        write(self.repo, "app/package.json", "{\n  \"name\": \"x\"\n}\n")
        git(self.repo, "rm", "-q", "package.json")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "move manifest")
        _, data, _ = changes(self.repo)
        self.assertEqual(sorted(data["files"]["dependency"]), ["app/package.json", "package.json"])


class LineEndingTest(RepoCase):
    def memory_md(self, data):
        (self.mem / "MEMORY.md").write_bytes(data)

    def folded(self):
        write(self.repo, ".agents/memory/inbox/20261118-101010-a.md", note())
        changes(self.repo)
        self.assertEqual(check(self.repo, "--apply")[0], 0)
        self.assertEqual(changes(self.repo, "--ack")[0], 0)

    def test_ack_keeps_crlf_line_endings(self):
        self.memory_md(b"# Memory\r\n\r\nRead first.\r\n")
        self.folded()
        raw = (self.mem / "MEMORY.md").read_bytes()
        self.assertNotRegex(raw, rb"(?<!\r)\n")
        self.assertRegex(raw, rb"Last update: \d{4}-\d{2}-\d{2}, head [0-9a-f]{7}\r\n")
        self.assertIn(b"Read first.\r\n", raw)

    def test_only_the_script_owned_line_changes(self):
        self.memory_md(b"# Memory\n\nLast update: 2026-01-01, head abc1234\n\n\nmixed\r\nend")
        self.folded()
        raw = (self.mem / "MEMORY.md").read_bytes()
        stripped = b"\n".join(l for l in raw.split(b"\n") if not l.startswith(b"Last update:"))
        self.assertEqual(stripped, b"# Memory\n\n\n\nmixed\r\nend")

    def test_the_failure_line_round_trips_without_touching_other_lines(self):
        for original in (b"# Memory\r\n\r\nRead first.\r\n", b"# Memory\n\n\nbody\n", b"# Memory"):
            with self.subTest(original=original):
                self.memory_md(original)
                memlib.set_failing(self.mem, "2026-11-18", "boom")
                self.assertIn(b"Memory update failing since 2026-11-18: boom", (self.mem / "MEMORY.md").read_bytes())
                self.assertTrue(memlib.clear_failing(self.mem))
                after = (self.mem / "MEMORY.md").read_bytes()
                self.assertEqual(after.rstrip(b"\r\n"), original.rstrip(b"\r\n"))
                if original.endswith(b"\n"):
                    self.assertEqual(after, original)


if __name__ == "__main__":
    unittest.main()
