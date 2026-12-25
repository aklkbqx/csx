#!/bin/sh
# Publish the version in console/__init__.py: push main, one tag, one GitHub release.
set -eu
cd "$(dirname "$0")/.."
repo=aklkbqx/csx
python=$(sh scripts/python.sh)
version=$("$python" -c 'from console import __version__; print(__version__)')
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
case "$version" in
    *-dev) fail "$version is a development version. Remove -dev to release it." ;;
esac
echo "$version" | grep -qE '^[0-9]+\.[0-9]+\.[0-9]+$' || fail "$version is not MAJOR.MINOR.PATCH."
published=$(git ls-remote --refs --tags origin 'v*' | sed 's|.*/v||')
newest=$(printf '%s\n' "$published" "$version" | sort -V | tail -1)
if [ "$newest" != "$version" ] || echo "$published" | grep -qxF "$version"; then
    fail "$version must be higher than every published version."
fi
[ "$(grep -m1 '^## ' CHANGELOG.md)" = "## $version - $(date +%F)" ] ||
    fail "CHANGELOG.md must start with: ## $version - $(date +%F)"
notes=$(mktemp)
trap 'rm -f "$notes"' EXIT
awk -v v="$version" '/^## /{on=($2==v);next} on' CHANGELOG.md >"$notes"
grep -q '[^[:space:]]' "$notes" || fail "CHANGELOG.md has no section for $version."
pids=
for test in tests/test_*.py; do
    "$python" -m unittest -q "tests.$(basename "$test" .py)" &
    pids="$pids $!"
done
for pid in $pids; do wait "$pid" || fail "Tests failed."; done

[ "${1:-}" = --publish ] || { echo "Ready: $tag. Run again with --publish."; exit 0; }
git tag -a "$tag" -m "CSX $version"
git push --atomic origin main "refs/tags/$tag"
gh release create "$tag" --repo "$repo" --verify-tag --title "CSX $tag" --notes-file "$notes"
