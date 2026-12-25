# CSX

CSX shows the Codex quota left on each of your accounts and switches between them, from the macOS terminal.

<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="media/tour-phone-dark.svg">
  <source media="(max-width: 600px)" srcset="media/tour-phone-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="media/tour-dark.svg">
  <img src="media/tour-light.svg" alt="CSX lists four accounts with the 5-hour and weekly quota left on each. The selection moves from Studio, at 18%, to Research, at 96%, and Research is saved as the default account.">
</picture>

## Install

You need macOS, [Homebrew](https://brew.sh) and the [Codex CLI](https://github.com/openai/codex).

```sh
brew install aklkbqx/tap/csx
csx login    # once for each account
csx
```

To try it with sample accounts first, run `csx --demo`. If something looks wrong, run `csx --doctor`.

## Switching while Codex is working

Press **Enter** on an account and choose what happens to running tasks. Every option saves the account as your default.

| Option | What happens |
| --- | --- |
| **Apply to shared daemon** | Codex reloads the account now, or restarts when it is idle |
| **Save without restart** | The account is ready for your next launch |
| **Open separate CLI** | A second Codex starts beside your running tasks |
| **Wait until idle** | CSX switches after the current tasks finish |

You only see the options that work on your Mac. A session that is already open can keep its old account. Run `/status` inside Codex to check.

## Everyday use

| Key | Action | Command | Action |
| --- | --- | --- | --- |
| **↑ ↓** | Move | `csx -s` | Print accounts and quota |
| **s** | Most quota first | `csx work` | Switch by name |
| **/** | Find an account | `csx --open work` | Switch and open a new CLI |
| **?** | All shortcuts | `csx --help` | All commands |

## Your accounts

Logins stay on your Mac in Codex's own folder, and emails are masked on screen. [codex-auth](https://github.com/Loongphy/codex-auth) handles sign-in. Checking quota contacts OpenAI. CSX never switches accounts on its own.

Update with `brew upgrade csx`. Do not run `codex logout` before switching, because the saved login may stop working.

[All keys and commands](docs/commands.md) · [Troubleshooting](docs/troubleshooting.md) · [Install from source](docs/install.md#from-source) · [Guides](https://csx.aklkbqx.com/guides/) · [Changelog](CHANGELOG.md)

[MIT licence](LICENSE). Not affiliated with OpenAI.
