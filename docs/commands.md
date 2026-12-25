# Keys and commands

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

## Switching options

Press **Enter** on an account to see the options available on your Mac.

![The switching options for a selected account](../media/switch.png)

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
| `csx -` | Return to the previous account ([newer registries only](accounts.md#registry-versions)) |
| `csx login` | Add an account. Use `--device-auth` to sign in with a code |
| `csx -s` | Print accounts and quota |
| `csx --open work` | Switch, then open a separate Codex CLI |
| `csx --wait work` | Wait until Codex is idle, then switch |
| `csx -n work` | Switch without restarting the daemon |
| `csx -r` | Restart the shared daemon without switching |
| `csx --doctor` | Check the installation, registry and daemon |
| `csx --version` | Print the installed version |

Add `--no-api` to use saved quota without going online, or `-d` to preview an action. `-f` allows a restart even when it interrupts active tasks. Run `csx --help` for the full list.
