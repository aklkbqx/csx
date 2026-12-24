#!/bin/sh
# Publish the version in console/__init__.py: push main, one tag, one GitHub release.
set -eu
cd "$(dirname "$0")/.."
repo=aklkbqx/csx
version=$(python3 -c 'from console import __version__; print(__version__)')
tag="v$version"
fail() { echo "$1" >&2; exit 1; }

[ "$(git branch --show-current)" = main ] || fail "Release from main."
[ -z "$(git status --porcelain)" ] || fail "Commit or set aside local changes first."
git fetch --quiet --no-tags origin main
git merge-base --is-ancestor origin/main HEAD || fail "main is behind origin."
# Local tags may include codex-auth versions fetched from upstream.
if git rev-parse --quiet --verify "refs/tags/$tag" >/dev/null; then
    fail "Tag $tag already exists."
fi
notes=$(mktemp)
trap 'rm -f "$notes"' EXIT
awk -v v="$version" '/^## /{on=($2==v);next} on' CHANGELOG.md >"$notes"
grep -q '[^[:space:]]' "$notes" || fail "CHANGELOG.md has no section for $version."
pids=
for test in tests/test_*.py; do
    python3 -m unittest -q "tests.$(basename "$test" .py)" &
    pids="$pids $!"
done
for pid in $pids; do wait "$pid" || fail "Tests failed."; done

[ "${1:-}" = --publish ] || { echo "Ready: $tag. Run again with --publish."; exit 0; }
git tag -a "$tag" -m "CSX $version"
git push --atomic origin main "refs/tags/$tag"
gh release create "$tag" --repo "$repo" --verify-tag --title "CSX $tag" --notes-file "$notes"
