from __future__ import annotations

import os
import re
import sys
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

SCOPE_PREFIX = "https://www.googleapis.com/auth/"
SCOPES = (SCOPE_PREFIX + "content",)
REQUIRED_ENV_VARS = ("GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET")


class ConfigurationError(RuntimeError):
    """Invalid or missing runtime configuration."""


def missing_required_env_vars(env: Mapping[str, str] | None = None) -> list[str]:
    source = os.environ if env is None else env
    return [name for name in REQUIRED_ENV_VARS if not source.get(name, "").strip()]


def default_token_dir(env: Mapping[str, str]) -> Path:
    if sys.platform == "darwin":
        root = Path.home() / "Library" / "Application Support"
    elif sys.platform.startswith("win"):
        root = Path(env.get("APPDATA") or Path.home() / "AppData" / "Roaming")
    else:
        root = Path(env.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return root / "flin-merchant-center-mcp"


@dataclass(frozen=True)
class Settings:
    client_id: str
    client_secret: str = field(repr=False)
    token_dir: Path
    oauth_port: int = 0
    quota_project: str | None = None

    @property
    def token_path(self) -> Path:
        return self.token_dir / "default.json"

    @property
    def scopes(self) -> tuple[str, ...]:
        return SCOPES


def resolve_token_path(*, settings: Settings, account: str | None = None) -> Path:
    if account is None:
        return settings.token_path
    # Canonical lower-case names prevent aliases on case-insensitive filesystems.
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", account) or account == "default":
        raise ConfigurationError("Use a lower-case account name other than default.")
    return settings.token_dir / f"{account}.json"


def load_settings(env: Mapping[str, str] | None = None) -> Settings:
    source = os.environ if env is None else env
    if missing_required_env_vars(source):
        raise ConfigurationError("Set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET.")
    try:
        port = int(source.get("GOOGLE_MERCHANT_OAUTH_PORT", "0"))
    except ValueError as exc:
        raise ConfigurationError("Invalid OAuth port.") from exc
    if not 0 <= port <= 65535:
        raise ConfigurationError("OAuth port must be between 0 and 65535.")
    token_dir = Path(
        source.get("GOOGLE_MERCHANT_TOKEN_DIR") or default_token_dir(source)
    ).expanduser()
    if not token_dir.is_absolute():
        raise ConfigurationError("GOOGLE_MERCHANT_TOKEN_DIR must be absolute.")
    quota_project = source.get("GOOGLE_MERCHANT_QUOTA_PROJECT", "").strip() or None
    if quota_project and not re.fullmatch(r"[a-z][a-z0-9-]{4,61}[a-z0-9]", quota_project):
        raise ConfigurationError("Invalid quota project ID.")
    return Settings(
        client_id=source["GOOGLE_CLIENT_ID"].strip(),
        client_secret=source["GOOGLE_CLIENT_SECRET"].strip(),
        token_dir=token_dir,
        oauth_port=port,
        quota_project=quota_project,
    )
