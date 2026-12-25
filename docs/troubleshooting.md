# Troubleshooting

Start with `csx --doctor`.

| Problem | What to do |
| --- | --- |
| `csx: command not found` | If you installed from source, add `~/.local/bin` to your `PATH`, then open a new terminal. |
| **Refresh failed · cached** | Check your connection and press **r**. The quota shown is the last saved copy. |
| Codex still uses the old account | Close and reopen that session, or run `csx -r` when no tasks are running. |
| **Wait until idle** is missing | CSX cannot detect sessions on this Mac. See [session detection](accounts.md#session-detection). |
| **Resize to 39 × 11 or larger** | Enlarge the terminal. The reset times appear beside the list from about 77 × 16. |

Do not run `codex logout` before switching. Logging out asks OpenAI to cancel that login, so the saved copy may stop working.

If none of this helps, [open an issue](https://github.com/aklkbqx/csx/issues) with the output of `csx --doctor`. Remove anything private first.
