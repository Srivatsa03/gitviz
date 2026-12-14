#!/usr/bin/env python3
"""Records docs/demo.gif.

Runs gitviz for real inside a pseudo-terminal, in a throwaway repo, writes an
asciinema cast, then turns it into a GIF with agg (https://github.com/asciinema/agg).

    python3 docs/make_gif.py
"""

import fcntl
import json
import os
import pty
import select
import struct
import subprocess
import sys
import tempfile
import termios
import time

HERE = os.path.dirname(os.path.abspath(__file__))
GITVIZ = os.path.join(HERE, "..", "gitviz")
WIDTH, HEIGHT = 82, 31
PROMPT = "\x1b[1;32m~/my-app\x1b[0m $ "


def run_in_pty(argv, cwd, env):
    """Run a command in a real pseudo-terminal, answer y if gitviz asks, return the output."""
    pid, fd = pty.fork()
    if pid == 0:
        fcntl.ioctl(0, termios.TIOCSWINSZ, struct.pack("HHHH", HEIGHT, WIDTH, 0, 0))
        os.chdir(cwd)
        os.execvpe(argv[0], argv, env)
    output, answered = b"", False
    while True:
        try:
            ready, _, _ = select.select([fd], [], [], 0.1)
            if ready:
                chunk = os.read(fd, 4096)
                if not chunk:
                    break
                output += chunk
            if not answered and b"[y/N]" in output:
                time.sleep(0.2)
                os.write(fd, b"y\n")
                answered = True
        except OSError:
            break
    os.waitpid(pid, 0)
    return output.decode("utf-8", "replace")


class Cast:
    def __init__(self):
        self.t = 0.0
        self.events = []

    def out(self, text, wait=0.0):
        self.t += wait
        self.events.append([round(self.t, 3), "o", text])

    def type(self, text):
        for ch in text:
            self.out(ch, 0.055)

    def write(self, path):
        with open(path, "w") as f:
            f.write(json.dumps({"version": 2, "width": WIDTH, "height": HEIGHT}) + "\n")
            for e in self.events:
                f.write(json.dumps(e) + "\n")


def main():
    tmp = tempfile.mkdtemp()
    remote = os.path.join(tmp, "remote.git")
    repo = os.path.join(tmp, "my-app")
    config = os.path.join(tmp, "gitconfig")
    with open(config, "w") as f:
        # Point a github-looking URL at the local bare repo, so the recording shows
        # a normal GitHub remote instead of a temp folder path.
        f.write('[user]\n\tname = demo\n\temail = demo@example.com\n'
                '[init]\n\tdefaultBranch = main\n'
                '[advice]\n\tdetachedHead = false\n'
                '[url "%s"]\n\tinsteadOf = https://github.com/you/my-app.git\n' % remote)
    env = dict(os.environ, GIT_CONFIG_GLOBAL=config, GIT_CONFIG_NOSYSTEM="1", TERM="xterm-256color")
    env.pop("NO_COLOR", None)

    def git(*args):
        subprocess.run(["git"] + list(args), cwd=repo, env=env, check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def write(name, text):
        with open(os.path.join(repo, name), "w") as f:
            f.write(text)

    subprocess.run(["git", "init", "-q", "--bare", remote], env=env, check=True)
    subprocess.run(["git", "clone", "-q", "https://github.com/you/my-app.git", repo], env=env,
                   check=True, stderr=subprocess.DEVNULL)
    write("login.html", "<h1>Login</h1>\n")
    write("style.css", "body {}\n")

    cast = Cast()

    def step(*args, hold=4.5):
        cast.out("\x1b[2J\x1b[H" + PROMPT, 0.0)
        cast.type("git " + " ".join(a if " " not in a else '"%s"' % a for a in args))
        text = run_in_pty([GITVIZ] + list(args), repo, env)
        # git prints where it really pushed (the temp folder); show the URL the repo was cloned from
        text = text.replace(remote, "https://github.com/you/my-app.git")
        cast.out("\r\n", 0.5)
        if "[y/N]" in text:
            before, after = text.split("[y/N]", 1)
            cast.out(before + "[y/N] ", 0.1)
            cast.out(after, 1.6)
        else:
            cast.out(text, 0.1)
        cast.t += hold

    step("add", "login.html")
    step("commit", "-m", "Add login page")
    step("push", "-u", "origin", "main", hold=5)
    write("login.html", "<h1>Broken</h1>\n")
    step("restore", "login.html", hold=5)

    git("switch", "-q", "-c", "dark-mode")
    write("style.css", "body { background: black; }\n")
    git("add", "style.css")
    git("commit", "-q", "-m", "Dark background")
    git("switch", "-q", "main")
    write("style.css", "body { background: white; }\n")
    git("add", "style.css")
    git("commit", "-q", "-m", "White background")
    step("merge", "dark-mode", hold=6)
    cast.out("", 0.0)  # an event at the end so the last hold actually shows

    cast_path = os.path.join(tmp, "demo.cast")
    cast.write(cast_path)
    gif = os.path.join(HERE, "demo.gif")
    subprocess.run(["agg", "--theme", "github-dark", "--font-size", "15", "--idle-time-limit", "7",
                    "--last-frame-duration", "6", cast_path, gif], check=True)
    print("wrote", gif)


if __name__ == "__main__":
    sys.exit(main())
