"""Dev/test-only launcher for the S04 #64 browser verification issuer.

Never used in production. Serves the same local RS256-signed synthetic issuer
used by the backend test suite, configured explicitly by the Playwright harness
so it can use distinct free loopback ports. Two synthetic accounts (a / b), no
real credentials and no external provider.

    S04_ISSUER_URL=http://127.0.0.1:8107 \
    S04_ISSUER_PORT=8107 \
    S04_REDIRECT_URI=http://127.0.0.1:5241/api/v1/auth/callback \
    uv --directory apps/backend run python scripts/run_s04_vocabulary_test_issuer.py
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import uvicorn

from tests.fixtures.local_issuer import IssuerConfig, create_issuer_app

issuer_url = os.environ["S04_ISSUER_URL"]
port = int(os.environ["S04_ISSUER_PORT"])
redirect_uri = os.environ["S04_REDIRECT_URI"]

app = create_issuer_app(
    IssuerConfig(
        issuer=issuer_url,
        client_id="s01-app",
        client_secret="synthetic-fixture-secret",
        redirect_uri=redirect_uri,
    )
)

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="error", access_log=False)
