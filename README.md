# gitviz

A small terminal helper that shows you what a git command actually did.

Most people don't struggle with remembering git commands. They struggle with not knowing where
their work is after running one. Did `git add` save anything? Is my commit on GitHub yet? Which
branch am I even on? gitviz answers that after every command, right below git's normal output.

![gitviz running add, commit, push, restore and a merge conflict](docs/demo.gif)

Your work in git lives in four places: your folder, the staging area, the commits on your laptop,
and the copy on GitHub (or GitLab, Bitbucket, whatever you use). gitviz lists them top to bottom
in that order and draws an arrow for whatever just moved. A filled dot means that spot has
something in it, an empty one means it doesn't.

It doesn't tell you what to run next. It just shows you where things are.

## Install

You need Python 3.9 or newer and git. There's nothing to pip install.

```bash
git clone https://github.com/Srivatsa03/gitviz.git
cd gitviz
./gitviz status        # try it on this repo
```

You can keep putting `./gitviz` in front of git commands, or hook it up so plain `git` shows the
diagram:

```bash
./gitviz --install     # adds a small git() function to ~/.zshrc or ~/.bashrc
source ~/.zshrc
```

To take it out again: `./gitviz --uninstall`.

Want to see it before using it on a real project? `./demo.sh` makes a throwaway repo in a temp
folder and walks through add, commit, push, a branch and a merge conflict. Press Enter to go
to the next step. The temp folder gets deleted at the end.

## Preview before you run something

Not sure what a command is going to do? Put `preview` in front of it. Nothing gets run, it just
tells you what would happen:

```
$ git preview reset --hard HEAD~2

 Preview  git reset --hard HEAD~2   (nothing was run)
 Working branch: main
 ──────────────────────────────────────────────────────────────
  ●  Your folder
  │    ✗ your unsaved edits in app.py thrown away for good
  │    ✗ the changes from those 2 commits would be gone from your folder too
  │
  ○  Staged
  │    no change
  │
  ●  Commits on your laptop
  │    → 2 commits would come off this branch: 620762b "fix header", 1d7c6dc "add footer"
  │
  ●  GitHub
  │      would still have 2 of them
 ──────────────────────────────────────────────────────────────
```

It works for `add`, `rm`, `commit`, `push`, `pull`, `fetch`, `merge`, `rebase`, `reset`, `restore`,
`checkout`, `switch`, `clean`, `stash`, `branch`, `revert` and `cherry-pick`. For merges it
checks which files would conflict. It also tells you when git would just refuse, like switching
branches with unsaved edits that would get in the way.

`git preview` works once you've run `--install`. Before that, use `./gitviz preview ...`.

For `push` and `pull` it goes by what git last heard from GitHub, so if someone pushed in the
last few minutes the real thing can differ. It never contacts the server itself.

## Compact mode

Once you know the basics, the full picture after every command can feel like a lot. Set
`GITVIZ_COMPACT=1` and you get two lines instead: what just happened, then where everything is.

```
 ✔ git commit  saved as commit 5634ce4
   main · folder clean · staged empty · laptop 1 not uploaded · GitHub 1 behind
```

Lost work and conflicts still show up in red, so you won't miss those. To keep it on, put
`export GITVIZ_COMPACT=1` in your `~/.zshrc` or `~/.bashrc`.

## What it covers

- `add`, `rm`, `mv`, `restore --staged`: which files went in or out of the next commit
- `commit`, `commit --amend`: the commit it made, and that it's only on your laptop for now
- `push`, `pull`, `fetch`: what went up, what came down, and whether your files changed
- `switch`, `checkout`, `branch`, `tag`: which branch you're on now
- `merge`, `rebase`, `cherry-pick`, `revert`: new commits, rewritten history, conflicts
- `reset`, `restore`, `clean`, `stash`: what moved back and what got thrown away
- `status`, `init`, `clone`: where everything is right now

Your aliases work too, so `git co` is treated as `checkout`.

## It asks before you lose work

A few commands delete stuff for good. For those, gitviz tells you what's about to go and waits
for a yes:

```
⚠  Careful: reset --hard throws away your uncommitted changes in 1 file (app.py). They cannot be brought back.
   Run it anyway? [y/N]
```

That covers `reset --hard` (when you have uncommitted changes), `push --force`, `clean -f`,
`restore <file>`, `checkout -- <file>`, `branch -D`, and `stash drop` / `stash clear`.

## It stays out of your way

- Commands like `log`, `diff` and `show` run as plain git.
- If the output is going into a pipe, a script, CI or your shell prompt, it runs as plain git.
  It only draws when you're typing at a terminal.
- The diagram goes to stderr, so git's own output doesn't change.
- Git hooks that call git won't draw anything.

A few environment variables if you need them:

| Variable | What it does |
|---|---|
| `GITVIZ_OFF=1` | plain git for that one command |
| `GITVIZ_COMPACT=1` | the short two-line version |
| `GITVIZ_NO_CONFIRM=1` | skip the "are you sure" prompt |
| `NO_COLOR=1` | no colours |
| `GITVIZ_GIT=/path/to/git` | use a specific git binary |

## Isn't this what GitLens does?

Not really. GitLens is a VS Code extension for people who already know git. It's great for
digging through history: who changed this line, what the file looked like last month, a graph
of every branch. lazygit and tig do similar things in the terminal.

gitviz answers a smaller question for people still learning: "I just typed a command, where is my
work now?" It sits under plain `git` in whatever terminal you already use, shows up right after
the command, and warns you before you lose something. If you're comfortable with git and live in
VS Code, you probably want GitLens instead.

## Running the tests

The tests make real throwaway repos and check what gitviz prints.

```bash
python3 -m unittest discover tests
```

The GIF at the top is made by `docs/make_gif.py`. It runs gitviz for real in a throwaway repo and
needs [agg](https://github.com/asciinema/agg) to turn the recording into a GIF.

## What's coming

Stuff I'm planning to add, roughly in this order:

- **Easier install.** `pipx install gitviz` and a Homebrew formula, so you don't have to clone
  the repo.
- **Faster on big repos.** It runs a handful of extra git commands before and after yours. That's
  fine on normal projects but can add up on huge ones.
- **Windows.** Right now it needs a Unix terminal and a bash or zsh function.
- **Other tools.** The same idea works for anything where you can't see what changed. Docker is
  next (images, containers, volumes), then Python virtualenvs and pip.

Smaller things that are known and on the list: really long file names get cut off with `…`, and
commands that point git at another folder (`git -C other/dir ...`) just run as plain git.

## License

MIT
