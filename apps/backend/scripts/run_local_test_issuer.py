"""Dev-only launcher for the isolated synthetic OIDC issuer (#72 evidence).

Never used in production. Starts the same fixture the pytest suite uses on
127.0.0.1:8001 with two synthetic accounts (a / b). No real credentials.

    uv --directory apps/backend run python scripts/run_local_test_issuer.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import uvicorn

from tests.fixtures.local_issuer import IssuerConfig, create_issuer_app

ISSUER_URL = "http://127.0.0.1:8001"
REDIRECT_URI = "http://127.0.0.1:5174/api/v1/auth/callback"

app = create_issuer_app(
    IssuerConfig(
        issuer=ISSUER_URL,
        client_id="s01-app",
        client_secret="synthetic-fixture-secret",
        redirect_uri=REDIRECT_URI,
    )
)

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8001, log_level="info", access_log=False)
