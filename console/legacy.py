"""Version-pinned adapter for the installed schema-3 CLI, which predates JSON output."""

import subprocess

from . import engine, sessions
from .diagnostics import supports
from .engine import EngineError
from .providers import COMPAT

FIELDS = ("alias", "email", "account_name")


def binary():
    path = COMPAT
    if path.is_file():
        result = subprocess.run(
            [path, "--version"], capture_output=True, timeout=5, check=False
        )
        if result.returncode == 0 and result.stdout.strip() == b"codex-auth 0.2.10":
            return path
    raise EngineError(
        "Registry v3 needs codex-auth 0.2.10. Check --doctor before upgrading."
    )


def invoke(*args):
    path = binary()
    if engine.registry_version() != 3:
        raise EngineError("Registry changed. Reopen CSX.")
    proc = subprocess.run(
        [path, *args],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        timeout=60,
        check=False,
    )
    if proc.returncode:
        raise EngineError("Legacy command failed. Check status before retrying.")


def accounts(offline):
    if not offline:
        invoke("list", "--api")
    data = engine.registry_data()
    if data.get("schema_version") != 3 or not isinstance(data.get("accounts"), list):
        raise EngineError("Invalid legacy account list.")
    rows = []
    for n, record in enumerate(data["accounts"], 1):
        if (
            not isinstance(record, dict)
            or not isinstance(record.get("account_key"), str)
            or not record["account_key"]
        ):
            raise EngineError("Invalid legacy account.")
        row = {key: record.get(key) for key in (*FIELDS, "plan", "account_key")}
        usage = record.get("last_usage") or {}
        if not isinstance(usage, dict):
            raise EngineError("Invalid legacy usage.")
        row.update(
            number=n,
            active=row["account_key"] == data.get("active_account_key"),
            usage={
                **usage,
                "source": "cache",
                "updated_at": record.get("last_usage_at"),
            },
        )
        rows.append(row)
    return rows


def matches(rows, query):
    return [
        row
        for row in rows
        if any(query.casefold() in str(row.get(f) or "").casefold() for f in FIELDS)
    ]


def select(rows, query, by_key):
    if by_key:
        found = [r for r in rows if r["account_key"] == query]
    elif query.isdecimal():
        found = [r for r in rows if r["number"] == int(query)]
    else:
        found = matches(rows, query)
    if len(found) != 1 or not query.strip() or query.startswith("-"):
        raise EngineError(
            "Choose one unique profile. Previous-account shortcut requires registry v4."
        )
    row = found[0]
    for field in FIELDS:
        value = row.get(field)
        if value and not value.startswith("-") and len(matches(rows, value)) == 1:
            return row, value
    raise EngineError("Ambiguous profile. Set a unique alias before switching.")


def switch(query, by_key=False):
    row, selector = select(accounts(True), query, by_key)
    invoke("switch", selector)
    if not any(
        r["active"] and r["account_key"] == row["account_key"] for r in accounts(True)
    ):
        raise EngineError("Switch unconfirmed. Check status before retrying.")
    info = sessions.get_daemon_info()
    state = info.get("status", "unknown")
    if state == "running":
        capable = supports(sessions.helper(), "app-server", "daemon", "reload-auth")
        if capable is not False:
            state = "unknown"
    return {"switched_to": row, "daemon": state}
