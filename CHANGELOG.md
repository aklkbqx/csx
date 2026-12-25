# Changelog

## 1.0.2 - 2026-12-25

- CSX installed from source no longer crashes when `python3` is older than 3.11. It uses a newer installed Python, or says what to install.
- The main screen shows the CSX version and credits.
- The README is shorter and opens with an animated tour. Full keys, commands, troubleshooting and source install are in `docs/`.

## 1.0.1 - 2026-12-25

- Install with Homebrew: `brew install aklkbqx/tap/csx`. Installing from source still works.
- The sample accounts in `csx --demo` now match the limits of real plans.
- The documentation covers plans with a weekly limit only, keychain storage and what `codex logout` does to a saved account.

## 1.0.0 - 2026-12-25

First tagged release of CSX, a Codex account switcher for macOS.

### Highlights

- Compare the 5-hour and 7-day quota left on every Codex account, with reset times.
- Saved quota appears immediately and refreshes by itself when CSX opens. There is no need to reload first.
- Redesigned terminal interface with search, sorting, account tools and a view of active sessions.
- Four ways to switch: apply to the shared daemon, save for the next launch, open a separate CLI, or wait until idle.
- CSX checks for active tasks before restarting the daemon and asks before interrupting them.
- `csx --demo` lets you try the interface with sample accounts.
- `csx --version` prints the installed version.

### Requirements

macOS, Python 3.11 or later, Git, npm and the Codex CLI.
