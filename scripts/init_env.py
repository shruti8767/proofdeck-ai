"""Create local Compose settings without replacing any existing configuration."""

import secrets
from pathlib import Path

path = Path(__file__).resolve().parents[1] / ".env"
try:
    with path.open("x", encoding="utf-8") as f:
        f.write("POSTGRES_PASSWORD=" + secrets.token_urlsafe(36) + "\n")
    print("Created local .env for Compose.")
except FileExistsError:
    print("Using existing .env.")
