"""Isolated synthetic OIDC issuer for #72 verification.

This is a *test fixture only* — a local ASGI app that issues RS256-signed ID
tokens for two synthetic accounts. It is never a staging/production provider,
uses no real credentials, and is configured explicitly by the test/browser
harness. It exercises the real Authlib client (authorization request, code
exchange, JWKS + signed claim validation), including S256 PKCE enforcement.
"""
from __future__ import annotations

import base64
import hashlib
import secrets
import socket
import threading
import time
from dataclasses import dataclass
from urllib.parse import urlencode

from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from joserfc import jwt
from joserfc.jwk import RSAKey

SYNTHETIC_ACCOUNTS = {
    "a": "synthetic-owner-a",
    "b": "synthetic-owner-b",
}


def free_port() -> int:
    """Return an unused loopback port for one isolated issuer instance."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


def start_issuer(app: FastAPI, port: int) -> tuple[object, threading.Thread]:
    """Serve the synthetic issuer on loopback; returns (server, thread)."""
    import uvicorn

    config = uvicorn.Config(
        app, host="127.0.0.1", port=port, log_level="error", access_log=False
    )
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, name=f"s01-test-issuer-{port}", daemon=True)
    thread.start()
    deadline = time.time() + 10
    while not server.started and time.time() < deadline:
        time.sleep(0.02)
    if not server.started:
        raise RuntimeError("synthetic issuer failed to start")
    return server, thread


def stop_issuer(server_object: object, thread: threading.Thread) -> None:
    server = server_object  # uvicorn.Server
    server.should_exit = True  # type: ignore[attr-defined]
    thread.join(timeout=5)


def _b64_int(value: int) -> str:
    raw = value.to_bytes((value.bit_length() + 7) // 8, "big")
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


@dataclass
class IssuerConfig:
    issuer: str = ""
    client_id: str = "s01-app"
    client_secret: str = "synthetic-fixture-secret"
    redirect_uri: str = "http://127.0.0.1:8000/api/v1/auth/callback"
    bad_nonce: bool = False
    bad_audience: bool = False
    bad_issuer: bool = False
    expired_token: bool = False
    reuse_code: bool = False
    omit_nonce_claim: bool = False


def create_issuer_app(config: IssuerConfig) -> FastAPI:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    numbers = private_key.public_key().public_numbers()
    key_id = "s01-local-test-key"
    jwk = {
        "kty": "RSA",
        "kid": key_id,
        "alg": "RS256",
        "use": "sig",
        "n": _b64_int(numbers.n),
        "e": _b64_int(numbers.e),
    }
    signing_key = RSAKey.import_key(private_key)
    authorization_endpoint = f"{config.issuer}/authorize"
    token_endpoint = f"{config.issuer}/token"
    jwks_uri = f"{config.issuer}/jwks"

    codes: dict[str, dict[str, object]] = {}

    app = FastAPI(title="s01-local-test-issuer")

    @app.get("/.well-known/openid-configuration")
    def discovery() -> dict[str, object]:
        return {
            "issuer": config.issuer,
            "authorization_endpoint": authorization_endpoint,
            "token_endpoint": token_endpoint,
            "jwks_uri": jwks_uri,
            "response_types_supported": ["code"],
            "subject_types_supported": ["public"],
            "id_token_signing_alg_values_supported": ["RS256"],
            "code_challenge_methods_supported": ["S256"],
        }

    @app.get("/jwks")
    def keys() -> dict[str, object]:
        return {"keys": [jwk]}

    @app.get("/authorize", response_class=HTMLResponse)
    def authorize(request: Request) -> object:
        params = dict(request.query_params)
        if params.get("response_type") != "code":
            return JSONResponse({"error": "unsupported_response_type"}, status_code=400)
        if params.get("client_id") != config.client_id:
            return JSONResponse({"error": "unauthorized_client"}, status_code=400)
        if params.get("redirect_uri") != config.redirect_uri:
            return JSONResponse({"error": "invalid_request", "detail": "redirect"}, status_code=400)
        if "openid" not in params.get("scope", "").split():
            return JSONResponse({"error": "invalid_scope"}, status_code=400)
        if params.get("code_challenge_method") != "S256" or not params.get("code_challenge"):
            return JSONResponse({"error": "invalid_request", "detail": "pkce"}, status_code=400)
        account = params.get("account")
        if account not in SYNTHETIC_ACCOUNTS:
            # Account picker — a plain GET link per synthetic account.
            base = urlencode(
                {k: v for k, v in params.items() if k != "account"}
            )
            return HTMLResponse(
                "<!doctype html><html><body><h1>Synthetic test issuer</h1>"
                + "".join(
                    f'<a id="login-{name}" href="/authorize?{base}&account={name}">'
                    f"Sign in as {name}</a><br>"
                    for name in SYNTHETIC_ACCOUNTS
                )
                + "</body></html>"
            )
        code = secrets.token_urlsafe(24)
        codes[code] = {
            "challenge": params["code_challenge"],
            "nonce": params.get("nonce", ""),
            "subject": SYNTHETIC_ACCOUNTS[account],
            "redirect_uri": params["redirect_uri"],
            "used": False,
            "issued_at": int(time.time()),
        }
        location = (
            f"{config.redirect_uri}?{urlencode({'code': code, 'state': params.get('state', '')})}"
        )
        return RedirectResponse(location, status_code=302)

    @app.post("/token")
    def token(
        grant_type: str = Form(...),
        code: str = Form(...),
        code_verifier: str = Form(...),
        redirect_uri: str = Form(...),
    ) -> JSONResponse:
        record = codes.get(code)
        if grant_type != "authorization_code" or record is None:
            return JSONResponse({"error": "invalid_grant"}, status_code=400)
        if bool(record["used"]) and not config.reuse_code:
            return JSONResponse({"error": "invalid_grant"}, status_code=400)
        if redirect_uri != record["redirect_uri"]:
            return JSONResponse({"error": "invalid_grant"}, status_code=400)
        digest = base64.urlsafe_b64encode(
            hashlib.sha256(code_verifier.encode("ascii")).digest()
        ).rstrip(b"=").decode("ascii")
        if not secrets.compare_digest(digest, str(record["challenge"])):
            return JSONResponse({"error": "invalid_grant"}, status_code=400)
        record["used"] = True

        now = int(time.time())
        nonce = str(record["nonce"])
        if config.bad_nonce:
            nonce = nonce + "-attacker"
        claims: dict[str, object] = {
            "iss": "https://attacker.example" if config.bad_issuer else config.issuer,
            "sub": record["subject"],
            "aud": "other-client" if config.bad_audience else config.client_id,
            "iat": now - 7300 if config.expired_token else now,
            "exp": now - 7200 if config.expired_token else now + 3600,
        }
        if not config.omit_nonce_claim:
            claims["nonce"] = nonce
        id_token = jwt.encode(
            {"alg": "RS256", "kid": key_id, "typ": "JWT"},
            claims,
            signing_key,
            algorithms=["RS256"],
        )
        return JSONResponse(
            {
                "access_token": "synthetic-access-" + secrets.token_urlsafe(12),
                "refresh_token": "synthetic-refresh-" + secrets.token_urlsafe(12),
                "id_token": id_token,
                "token_type": "Bearer",
                "expires_in": 3600,
            }
        )

    return app
