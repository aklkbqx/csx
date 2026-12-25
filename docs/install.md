# Install, update and uninstall

CSX runs on macOS and needs the [Codex CLI](https://github.com/openai/codex).

## Homebrew

```sh
brew install aklkbqx/tap/csx
```

**Update:** `brew upgrade csx`. **Uninstall:** `brew uninstall csx`. Your accounts are stored separately and stay in place.

## From source

This needs Python 3.11 or later, Git and npm, and `~/.local/bin` in your `PATH`.

```sh
git clone https://github.com/aklkbqx/csx.git
cd csx
./scripts/install-csx.sh
```

To update, run `git pull` and the installer again. To uninstall, delete `~/.local/bin/csx` and `~/.local/share/csx`. If you move to Homebrew, uninstall this copy first so that it does not run instead.

## Development

CSX uses only the Python standard library. Run the tests from the repository root after installing. They use sample accounts and temporary directories.

```sh
"$(sh scripts/python.sh)" -m unittest discover -s tests
```

`scripts/tour.py` draws everything in `media/` from the real screens and sample accounts. It needs Pillow and FFmpeg.

[Versions and releases](releasing.md) explains how a version is published.
