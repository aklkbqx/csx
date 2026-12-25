# Versions and releases

## Version numbers

`console/__init__.py` holds the only version number in the code. CSX uses `MAJOR.MINOR.PATCH`:

| Raise | When |
| --- | --- |
| PATCH | Fixes and small display or wording changes |
| MINOR | A new command, option, screen or switching mode that keeps existing ones working |
| MAJOR | Something people rely on changes or goes away: a command, an option, a supported registry version, or the oldest supported Python or macOS |

- Unreleased code is marked `-dev`, such as `1.0.2-dev`. The main screen and `csx --version` show it, so a development build is never mistaken for a release.
- Raise the version once, with the first change after a release: set the next number with `-dev` and start a changelog section such as `## 1.0.3 - Unreleased`. Later changes join the same version, and a bigger change can raise it further.
- Write each change people will notice in `CHANGELOG.md` under that version, in the same commit.
- A published version is final. Never move its tag or replace its contents. Fix a bad release with a new PATCH.
- Documentation or test changes alone do not need a release.

## Before a release

1. Run the tests, then try the change in `csx --demo`.
2. Remove `-dev` from the version and replace `Unreleased` in `CHANGELOG.md` with the release day.
3. Rebuild the media with `scripts/tour.py` and look at the result. The pictures show the version, so do this after removing `-dev`.
4. Check that the README and `csx --help` still match the behavior.
5. Commit everything on `main`.

## Release

```sh
sh scripts/release.sh            # checks only
sh scripts/release.sh --publish  # push main and the tag, then create the GitHub release
```

The script stops if the branch, the version, the changelog or a test is not ready. Push only the tag it creates: a clone may also hold codex-auth tags, so never use `git push --tags`.

## After a release

1. Update `url` and `sha256` in the [Homebrew formula](https://github.com/aklkbqx/homebrew-tap), using the archive of the new tag.
2. Run `brew audit --strict --online aklkbqx/tap/csx` and `brew test aklkbqx/tap/csx`.
3. Confirm that `csx --version` prints the new version from both install methods.

A release is finished when GitHub, Homebrew and the website show the same version.
