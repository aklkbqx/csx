<div align="center">

[![CSX, a Codex account switcher, comparing 5-hour and weekly quota for four accounts in a macOS terminal](media/cover.png)](media/tour.mp4)

# CSX: Codex account switcher for macOS

**Switch between multiple Codex CLI accounts from your terminal, and see the 5-hour and weekly quota left on each one.**

[Watch the tour (28 s)](media/tour.mp4) · [Install](#install) · [Keys](#keys) · [Switching](#switch-codex-accounts) · [Commands](#commands) · [FAQ](#faq) · [Website](https://csx.aklkbqx.com)

</div>

- **Compare quota at a glance.** Every account shows what remains in its 5-hour and 7-day windows, and when each resets.
- **Start without waiting.** Saved quota appears first and updates by itself while you browse.
- **Protect running work.** CSX checks for active tasks before it restarts anything, and asks before interrupting them.

![Comparing Codex quota, searching accounts and switching between them in CSX](media/tour.gif)

The images and video use the built-in sandbox and its sample accounts.

## Install

You need macOS and the [Codex CLI](https://github.com/openai/codex). With [Homebrew](https://brew.sh):

```sh
brew install aklkbqx/tap/csx
csx --demo                 # optional: try it with sample accounts
csx --doctor               # check the setup
```

Add each account with `csx login`, then run `csx`.

**Update:** `brew upgrade csx`. **Uninstall:** `brew uninstall csx`. Your accounts are stored separately and stay in place.

### Install from source

This needs Python 3.11 or later, Git and npm, and `~/.local/bin` in your `PATH`.

```sh
git clone https://github.com/aklkbqx/csx.git
cd csx
./scripts/install-csx.sh
```

To update, run `git pull` and the installer again. To uninstall, delete `~/.local/bin/csx` and `~/.local/share/csx`. If you move to Homebrew, uninstall this copy first so that it does not run instead.

## Keys

| Key | Action |
| --- | --- |
| **↑ ↓** or **j k** | Move through accounts |
| **Enter** | Choose how to switch to the selected account |
| **/** | Find an account by name, email or plan. **Esc** clears the search |
| **s** | Sort by 5-hour quota, 7-day quota or saved order |
| **r** | Refresh quota now |
| **Tab** | Show active sessions by project. Press again to return |
| **→** | Open account tools |
| **?** | Show all shortcuts |
| **←** or **q** | Go back or quit |

**●** marks the account saved as your default. **5H** and **7D** show the percentage *remaining*, and a dash means there is no figure for that window. Some plans, such as Pro, have only a weekly limit, so **5H** shows a dash for them. The header shows when quota was last updated, or tells you that a refresh failed and the saved values are still on screen.

## Switch Codex accounts

Press **Enter** on an account to see the options available on your Mac.

![The switching options for a selected account](media/switch.png)

| Option | Use it when |
| --- | --- |
| **Apply to shared daemon** | You want the change now. CSX reloads the account if the daemon supports it, and otherwise restarts the daemon when it is idle. |
| **Save without restart** | You only need the account for your next launch. A compatible daemon may still reload it. |
| **Open separate CLI** | Other tasks are running and you want to work beside them. The shared daemon stays up. |
| **Wait until idle** | Current tasks should finish first. Press **Ctrl+C** to stop waiting. |

Each of these saves the account as your default. If CSX offers **Switch + restart now**, review the affected tasks first, because a restart can interrupt them.

A session that is already open may keep its previous account until the daemon reloads or restarts. Run `/status` inside Codex to see which account it is using.

## Commands

| Command | Action |
| --- | --- |
| `csx` | Open the account picker |
| `csx work` | Switch directly by name, number or part of an email. It must match one account |
| `csx -` | Return to the previous account ([newer registries only](docs/accounts.md#registry-versions)) |
| `csx login` | Add an account. Use `--device-auth` to sign in with a code |
| `csx -s` | Print accounts and quota |
| `csx --open work` | Switch, then open a separate Codex CLI |
| `csx --wait work` | Wait until Codex is idle, then switch |
| `csx -n work` | Switch without restarting the daemon |
| `csx -r` | Restart the shared daemon without switching |
| `csx --doctor` | Check the installation, registry and daemon |
| `csx --version` | Print the installed version |

Add `--no-api` to use saved quota without going online, or `-d` to preview an action. `-f` allows a restart even when it interrupts active tasks. Run `csx --help` for the full list.

## Your account data

Accounts stay on your Mac in Codex's own directory (`CODEX_HOME`). CSX uses [codex-auth](https://github.com/Loongphy/codex-auth) to sign in and save them, and masks email addresses on screen. Refreshing quota contacts OpenAI.

[Account storage](docs/accounts.md) covers registry versions, upgrades and session detection.

## Troubleshooting

Start with `csx --doctor`.

| Problem | What to do |
| --- | --- |
| `csx: command not found` | If you installed from source, add `~/.local/bin` to your `PATH`, then open a new terminal. |
| **Refresh failed · cached** | Check your connection and press **r**. The quota shown is the last saved copy. |
| Codex still uses the old account | Close and reopen that session, or run `csx -r` when no tasks are running. |
| **Wait until idle** is missing | CSX cannot detect sessions on this Mac. See [session detection](docs/accounts.md#session-detection). |
| **Resize to 39 × 11 or larger** | Enlarge the terminal. The reset times appear beside the list from about 77 × 16. |

## FAQ

**How do I use multiple Codex accounts on one Mac?** Run `csx login` once for each account. After that, `csx` lists them all and switches between them without signing in again. The guide to [multiple Codex accounts](https://csx.aklkbqx.com/guides/multiple-codex-accounts/) also covers separate Codex folders.

**How do I check my Codex usage limits?** Run `csx` for the interactive view or `csx -s` to print every account. Both show the quota left in the 5-hour and weekly windows. See [which limits apply to each plan](https://csx.aklkbqx.com/guides/codex-usage-limits/).

**Can I switch while Codex is working?** Yes. Choose **Open separate CLI** to use the new account beside running tasks, or **Save without restart** to use it at your next launch.

**Should I run `codex logout` before switching?** No. Logging out asks OpenAI to cancel that login, so the saved copy may stop working. Switch in CSX instead.

**How is CSX different from codex-auth?** codex-auth signs in and stores the accounts, and CSX adds the picker and the switching options. See [CSX vs codex-auth](https://csx.aklkbqx.com/guides/csx-vs-codex-auth/) or [compare other tools](https://csx.aklkbqx.com/guides/codex-account-switchers/).

**Does CSX rotate accounts automatically?** No. It switches only when you choose an account.

**Does it work on Linux or Windows?** No, CSX supports macOS only.

## Development

CSX uses only the Python standard library. Run the tests from the repository root after installing; they use sample accounts and temporary directories.

```sh
python3 -m unittest discover -s tests
```

`python3 scripts/tour.py` records the sandbox and rebuilds everything in `media/`. It needs Pillow and FFmpeg.

See the [changelog](CHANGELOG.md) for what changed in each version.

## License

[MIT](LICENSE). CSX is an independent project and is not affiliated with OpenAI.
