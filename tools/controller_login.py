"""Login for the robot controller (RWS). No credential lives in this repository.

Order: environment GOFA_USER / GOFA_PASS, then secrets.local.env in the repository root
(git-ignored, template: secrets.example.env). See docs/local-secrets.md.
"""
from __future__ import annotations

import os
from pathlib import Path

ENV_FILE = Path(__file__).resolve().parents[1] / "secrets.local.env"


def read_env_file(path: Path) -> dict[str, str]:
    """KEY=VALUE lines; blank lines and # comments are ignored, quotes are optional."""
    values: dict[str, str] = {}
    if not path.is_file():
        return values
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        values[key.strip()] = value
    return values


def controller_login(env_file: Path = ENV_FILE) -> tuple[str, str]:
    """(user, password), or SystemExit with a hint when nothing is configured."""
    values = read_env_file(env_file)
    user = os.environ.get("GOFA_USER") or values.get("GOFA_USER", "")
    password = os.environ.get("GOFA_PASS") or values.get("GOFA_PASS", "")
    if not user or not password:
        raise SystemExit(
            "No controller login. Copy secrets.example.env to secrets.local.env and fill it in, "
            "or set GOFA_USER and GOFA_PASS (docs/local-secrets.md)."
        )
    return user, password
