#!/usr/bin/env bash
# Live demo: builds a throwaway project with a fake GitHub remote and walks through
# a normal day with git, showing gitviz after each command. Press Enter between steps.
# Nothing outside a temp folder is touched.
set -e
GV="$(cd "$(dirname "$0")" && pwd)/gitviz"
D="$(mktemp -d)"; trap 'rm -rf "$D"' EXIT
export GIT_AUTHOR_NAME=demo GIT_AUTHOR_EMAIL=demo@example.com GIT_COMMITTER_NAME=demo GIT_COMMITTER_EMAIL=demo@example.com
cd "$D"; git init -q --bare -b main github.git
git clone -q github.git my-app 2>/dev/null; cd my-app; git checkout -q -b main 2>/dev/null || true

step() { [ -n "$NOPAUSE" ] || read -r -p $'\n\033[2m[Enter] next step\033[0m ' _ </dev/tty; printf '\n\033[1;36m$ git %s\033[0m\n' "$*"; "$GV" "$@" || true; }

echo '<h1>Login</h1>' > login.html; echo 'body{}' > style.css
step status
step add login.html
step commit -m "Add login page"
step push -u origin main
echo '<h1>Broken</h1>' > login.html
step restore login.html
step switch -c dark-mode
echo 'body{background:#000}' > style.css; git add style.css; git commit -qm "Dark background"
git switch -q main; echo 'body{background:#fff}' > style.css; git add style.css; git commit -qm "White background"
step merge dark-mode
