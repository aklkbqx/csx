"""Translate requests to the external JSON account provider."""

import json
import os
import subprocess
from pathlib import Path

from .providers import CURRENT as ENGINE


class EngineError(Exception):
    pass


def request(command, *args):
    try:
        result = subprocess.run(
            [str(ENGINE), command, *args, "--json"],
            capture_output=True,
            timeout=60,
            check=False,
            stdin=subprocess.DEVNULL,
        )
    except FileNotFoundError:
        raise EngineError("Missing account provider. Run scripts/install-csx.sh.")
    except (OSError, subprocess.TimeoutExpired):
        raise EngineError(
            "Engine unavailable or timed out. Check status before retrying."
        )
    try:
        doc = json.loads(result.stdout)
    except ValueError:
        raise EngineError("Invalid engine response. Check the provider version.")
    if not isinstance(doc, dict) or doc.get("schema_version") != 1 or result.returncode:
        raise EngineError(
            "Account request failed. Check the selector and local registry."
        )
    if doc.get("command") != ("switch" if command == "-" else command):
        raise EngineError("Unexpected response from account engine.")
    if doc["command"] == "switch" and not isinstance(doc.get("switched_to"), dict):
        raise EngineError("Switch unconfirmed. Check status before retrying.")
    return doc


def accounts(offline):
    rows = request("list", "--skip-api" if offline else "--api").get("accounts")
    if not isinstance(rows, list) or not all(
        isinstance(row, dict)
        and isinstance(row.get("account_key"), str)
        and row["account_key"]
        and not row["account_key"].startswith("-")
        for row in rows
    ):
        raise EngineError("Invalid account list.")
    return rows


def switch(query):
    if query == "-":
        return request("-", "--no-restart-daemon")
    if not query.strip() or query.startswith("-"):
        raise EngineError("Invalid selector.")
    return request("switch", query, "--no-restart-daemon")


def registry_data():
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    registry = home / "accounts" / "registry.json"
    if not registry.exists():
        return {}
    try:
        data = json.loads(registry.read_bytes())
    except ValueError:
        raise EngineError("Invalid registry. Check the file before proceeding.")
    if not isinstance(data, dict) or not data:
        raise EngineError("Invalid account registry.")
    return data


def registry_version():
    data = registry_data()
    if not data:
        return None
    version = data.get("schema_version", 2)
    if type(version) is not int:
        raise EngineError("Invalid registry version.")
    return version


def check_registry(migrate):
    version = registry_version()
    if version is None or version == 4 or (migrate and version in (2, 3)):
        return
    if version in (2, 3):
        raise EngineError(
            "Legacy registry. Back up accounts first. Run csx --migrate -s --no-api to upgrade. Older clients may stop working."
        )
    raise EngineError("Unsupported registry version. No changes made.")
