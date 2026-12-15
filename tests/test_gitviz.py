"""Runs gitviz against real throwaway repos and checks what it prints.

    python3 -m unittest discover tests
"""

import os
import subprocess
import tempfile
import unittest

GITVIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gitviz")

ENV = dict(
    os.environ,
    NO_COLOR="1",
    COLUMNS="100",
    GIT_AUTHOR_NAME="test", GIT_AUTHOR_EMAIL="test@example.com",
    GIT_COMMITTER_NAME="test", GIT_COMMITTER_EMAIL="test@example.com",
    GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
)


class GitvizTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = self.tmp.name
        self.git(["init", "-q", "--bare", "-b", "main", "remote.git"], cwd=root)
        self.git(["clone", "-q", "remote.git", "app"], cwd=root)
        self.repo = os.path.join(root, "app")
        self.git(["symbolic-ref", "HEAD", "refs/heads/main"])

    def tearDown(self):
        self.tmp.cleanup()

    def git(self, args, cwd=None):
        subprocess.run(["git"] + args, cwd=cwd or self.repo, env=ENV, check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def write(self, name, text):
        with open(os.path.join(self.repo, name), "w") as f:
            f.write(text)

    def read(self, name):
        with open(os.path.join(self.repo, name)) as f:
            return f.read()

    def gitviz(self, *args, force=True, confirm=False, compact=False):
        env = dict(ENV)
        if compact:
            env["GITVIZ_COMPACT"] = "1"
        if force:
            env["GITVIZ_FORCE"] = "1"
        if confirm:
            env["GITVIZ_NO_CONFIRM"] = "1"
        r = subprocess.run([GITVIZ] + list(args), cwd=self.repo, env=env,
                           stdin=subprocess.DEVNULL, capture_output=True, text=True)
        return r.stderr

    def commit(self, name, text, msg):
        self.write(name, text)
        self.git(["add", name])
        self.git(["commit", "-q", "-m", msg])

    # --- the main flow

    def test_add_shows_file_moving_to_staged(self):
        self.write("login.html", "hi")
        out = self.gitviz("add", "login.html")
        self.assertIn("Working branch: main", out)
        self.assertIn("▼  git add  moved login.html here", out)
        self.assertIn("login.html   new file  ← just now", out)

    def test_commit_shows_new_commit(self):
        self.write("a.txt", "a")
        self.git(["add", "a.txt"])
        out = self.gitviz("commit", "-q", "-m", "first")
        self.assertIn("▼  git commit  saved as commit", out)
        self.assertIn("first  ← just now", out)

    def test_push_shows_in_sync(self):
        self.commit("a.txt", "a", "first")
        out = self.gitviz("push", "-q", "-u", "origin", "main")
        self.assertIn("▼  git push  uploaded your branch", out)
        self.assertIn("✔ same as your laptop", out)
        self.assertIn("linked to origin/main", out)

    def test_unstage_points_up(self):
        self.commit("a.txt", "a", "first")
        self.write("a.txt", "changed")
        self.git(["add", "a.txt"])
        out = self.gitviz("restore", "--staged", "a.txt")
        self.assertIn("▲  git restore  moved a.txt back up", out)

    def test_switch_shows_branch_change(self):
        self.commit("a.txt", "a", "first")
        out = self.gitviz("switch", "-c", "dark-mode")
        self.assertIn("main → dark-mode", out)

    def test_conflict_is_called_out(self):
        self.commit("a.txt", "base", "base")
        self.git(["switch", "-q", "-c", "other"])
        self.commit("a.txt", "theirs", "theirs")
        self.git(["switch", "-q", "main"])
        self.commit("a.txt", "ours", "ours")
        out = self.gitviz("merge", "other")
        self.assertIn("CONFLICT: both branches changed this file", out)
        self.assertIn("A merge is in progress.", out)

    # --- safety

    def test_risky_command_is_cancelled_without_a_yes(self):
        self.commit("a.txt", "a", "first")
        self.write("a.txt", "unsaved work")
        out = self.gitviz("reset", "--hard")
        self.assertIn("Careful", out)
        self.assertIn("Cancelled", out)
        self.assertEqual(self.read("a.txt"), "unsaved work")

    def test_discard_is_shown_after_a_yes(self):
        self.commit("a.txt", "a", "first")
        self.write("a.txt", "unsaved work")
        out = self.gitviz("restore", "a.txt", confirm=True)
        self.assertIn("a.txt   ✗ edits thrown away", out)
        self.assertEqual(self.read("a.txt"), "a")

    # --- staying out of the way

    # --- compact mode

    def test_compact_is_two_lines(self):
        self.write("login.html", "hi")
        out = self.gitviz("add", "login.html", compact=True)
        lines = [l for l in out.splitlines() if l.strip()]
        self.assertEqual(len(lines), 2, out)
        self.assertIn("✔ git add  login.html → Staged", lines[0])
        self.assertIn("main · folder clean · staged 1 file · laptop no commits yet", lines[1])

    def test_compact_after_commit_and_push(self):
        self.commit("a.txt", "a", "first")
        out = self.gitviz("push", "-q", "-u", "origin", "main", compact=True)
        self.assertIn("uploaded your branch to Online copy", out)
        self.assertIn("Online copy same", out)
        self.write("a.txt", "b")
        self.git(["commit", "-qam", "second"])
        out = self.gitviz("status", compact=True)
        self.assertIn("laptop 1 not uploaded · Online copy 1 behind", out)

    def test_compact_still_shows_lost_work_and_conflicts(self):
        self.commit("a.txt", "a", "first")
        self.write("a.txt", "changed")
        out = self.gitviz("restore", "a.txt", confirm=True, compact=True)
        self.assertIn("edits thrown away in a.txt", out)
        self.git(["switch", "-q", "-c", "other"])
        self.commit("a.txt", "other side", "theirs")
        self.git(["switch", "-q", "main"])
        self.commit("a.txt", "this side", "ours")
        out = self.gitviz("merge", "other", compact=True)
        self.assertIn("✗ git merge  stopped on a conflict in a.txt", out)
        self.assertIn("folder 1 conflict", out)

    # --- preview

    def preview(self, *args):
        r = subprocess.run([GITVIZ, "preview"] + list(args), cwd=self.repo, env=ENV,
                           stdin=subprocess.DEVNULL, capture_output=True, text=True)
        return r.stdout

    def state(self):
        r = subprocess.run("git status --porcelain; git for-each-ref; git stash list; ls -a",
                           shell=True, cwd=self.repo, env=ENV, capture_output=True, text=True)
        return r.stdout

    def test_preview_reset_hard_lists_what_would_go(self):
        self.commit("a.txt", "1", "one")
        self.commit("a.txt", "2", "two")
        self.write("a.txt", "unsaved")
        before = self.state()
        out = self.preview("reset", "--hard", "HEAD~1")
        self.assertIn("Preview  git reset --hard HEAD~1   (nothing was run)", out)
        self.assertIn("✗ your unsaved edits in a.txt thrown away for good", out)
        self.assertIn('1 commit would come off this branch', out)
        self.assertIn('"two"', out)
        self.assertEqual(before, self.state())
        self.assertEqual(self.read("a.txt"), "unsaved")

    def test_preview_push_and_force_push(self):
        self.commit("a.txt", "1", "one")
        self.git(["push", "-q", "-u", "origin", "main"])
        self.commit("b.txt", "2", "two")
        self.assertIn("would get 1 commit", self.preview("push"))
        # rewrite history so the remote has a commit we no longer have
        self.git(["reset", "-q", "--soft", "HEAD~1"])
        self.git(["commit", "-q", "--amend", "-m", "one, reworded"])
        self.assertIn("push would be refused", self.preview("push"))
        out = self.preview("push", "--force")
        self.assertIn("would be wiped from Online copy", out)
        self.assertIn('"one"', out)

    def test_preview_merge_predicts_conflict(self):
        self.commit("a.txt", "base", "base")
        self.git(["switch", "-q", "-c", "other"])
        self.commit("a.txt", "theirs", "theirs")
        self.git(["switch", "-q", "main"])
        self.commit("a.txt", "ours", "ours")
        before = self.state()
        out = self.preview("merge", "other")
        self.assertIn("a.txt", out)
        self.assertIn("conflict", out)
        self.assertEqual(before, self.state())

    def test_preview_branch_delete_warns_about_lost_commits(self):
        self.commit("a.txt", "1", "one")
        self.git(["switch", "-q", "-c", "side"])
        self.commit("b.txt", "2", "only on side")
        self.git(["switch", "-q", "main"])
        out = self.preview("branch", "-D", "side")
        self.assertIn("1 commit only on side would be lost", out)
        self.assertIn("git would refuse", self.preview("branch", "-d", "side"))

    def test_preview_unknown_command(self):
        self.commit("a.txt", "1", "one")
        self.assertIn("I can't preview git log yet", self.preview("log"))

    def test_plain_git_when_not_a_terminal(self):
        self.write("a.txt", "a")
        out = self.gitviz("add", "a.txt", force=False)
        self.assertNotIn("Working branch", out)

    def test_other_commands_untouched(self):
        self.commit("a.txt", "a", "first")
        out = self.gitviz("log", "--oneline")
        self.assertNotIn("Working branch", out)

    def test_never_tells_you_what_to_type(self):
        self.write("a.txt", "a")
        for args in (["status"], ["add", "a.txt"], ["commit", "-q", "-m", "x"]):
            self.assertNotIn("Next:", self.gitviz(*args))


if __name__ == "__main__":
    unittest.main()
