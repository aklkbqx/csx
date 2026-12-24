# Account storage

CSX reads and switches the accounts saved in `CODEX_HOME`. [codex-auth](https://github.com/Loongphy/codex-auth) handles sign-in and writes the account data. CSX uses its own copies and leaves any global `codex-auth` command unchanged. Homebrew keeps them inside the CSX package, and the source installer keeps them in `~/.local/share/csx/providers`.

Accounts are read from `auth.json`. Codex writes that file by default. If `cli_auth_credentials_store` in `config.toml` is set to `keyring` or `auto`, Codex may keep the login in the macOS keychain instead, where CSX cannot save or switch it. Set it to `file` and sign in again with `csx login`. The file contains access tokens, so treat it like a password.

A separate Codex CLI opened from CSX uses the same `CODEX_HOME`.

## Registry versions

CSX picks the matching codex-auth version for the registry it finds:

| Registry | codex-auth |
| --- | --- |
| Version 3 | 0.2.10 |
| Version 4, or no registry yet | 0.4.1 |

Refreshing quota on a version 3 registry also needs Node.js 22 or later.

Installing or updating CSX never upgrades the registry. `csx -` needs version 4.

To upgrade from version 3, back up `CODEX_HOME` somewhere secure, then run:

```sh
csx --migrate -s --no-api
```

Older clients may be unable to read the upgraded registry.

## Session detection

CSX detects active tasks through `syshold`, an optional local helper that is not included or publicly distributed. Without it, CSX cannot tell whether Codex is busy, so it:

- leaves out **Wait until idle**;
- skips automatic restarts;
- still saves accounts, reloads them on compatible daemons and opens a separate CLI.

`csx --doctor` shows whether session detection is available.
