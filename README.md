<div align="center">

# CSX

**Switch Codex accounts on macOS with the arrow keys and Enter.**

[Watch the 21-second tour](media/tour.mp4) · [Quick start](#start) · [Switching modes](#switch) · [Installation](#install)

[![CSX shows remaining quota for four profiles and both reset times for Studio](media/cover.png)](media/tour.mp4)

</div>

<a id="start"></a>

## Quick start

Run `csx` in Terminal. Use **↑ ↓** to browse profiles. The **●** marks the saved default, and the purple highlight follows your selection. Press **Enter** to see the switching modes available on your Mac.

| Control | What it does |
| --- | --- |
| **Tab** | Show running tasks and pending approvals. Press again to return. |
| **→** | Open tools to refresh quota, sort profiles, or view shortcuts. |
| **←** | Go back one screen or exit from the profile list. |

**5H** and **7D** show the percentage of quota remaining in each window. A dash means no data is available.

To try the interface before installing, run `./csx --demo` from the cloned repository. The cover and video use this sandbox. It shows sample profiles and discards your selection.

<a id="switch"></a>

## Switching modes

| Choose | When to use it |
| --- | --- |
| **Open separate CLI** | Start a separate Codex CLI in the same terminal while other tasks continue. The shared daemon stays running. |
| **Save without restart** | Save the default for your next launch. A compatible daemon may still reload the account in place. |
| **Wait until idle** | Let active tasks finish before switching. Press Ctrl+C to cancel the wait. |
| **Apply to shared daemon** | Reload the account if supported. Otherwise, CSX checks for active tasks before restarting. |

Every successful switch updates the default account in `CODEX_HOME`. A separate CLI shares that directory. If **Switch + restart now** appears, review the affected tasks before confirming. A restart can interrupt them.

Run `csx --doctor` to check CLI capabilities, daemon status, and session detection. Use `/status` inside Codex to confirm which account that client is using. An existing session may keep its previous account until the daemon reloads or restarts.

<a id="install"></a>

## Installation

Install Python 3.11 or later, Git, npm, and the Codex CLI. Add `~/.local/bin` to your `PATH`. CSX uses `syshold` to detect active tasks and skips automatic restarts when it cannot verify session activity.

```sh
git clone https://github.com/aklkbqx/csx.git
cd csx
./scripts/install-csx.sh
csx --doctor
csx
```

Run `csx login` to add an account or `csx -s --no-api` to view local quota snapshots. Online refreshes contact OpenAI.

### Account storage

CSX handles the interface, profile selection, and session checks in Python. It calls [codex-auth](https://github.com/Loongphy/codex-auth) to sign in and write account data. The installer keeps versioned binaries in `~/.local/share/csx/providers` and leaves your global commands unchanged.

| Registry | Provider |
| --- | --- |
| v3 | codex-auth 0.2.10 for existing profiles |
| v4 or a new registry | codex-auth 0.4.1 through its JSON interface |

Installation preserves the registry version. Before upgrading with `csx --migrate -s --no-api`, securely back up your account data. Older clients may be unable to read the upgraded registry.

### Tests and video recording

After installation, run these commands from the repository root. The tests use sample accounts and temporary directories. Recording the tour also requires Pillow and FFmpeg.

```sh
python3 -m unittest discover -s tests
python3 scripts/tour.py
```
