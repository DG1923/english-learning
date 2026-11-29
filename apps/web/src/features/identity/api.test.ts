import { afterEach, describe, expect, it, vi } from "vitest"
import { getCurrentSession, getIdentityConfig,logoutIdentity } from "./api"

function jsonResponse(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  })
}

describe("shared identity API client", () => {
  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it("reads public (non-secret) identity configuration", async () => {
    const config = {
      enabled: true,
      issuer: "http://127.0.0.1:8001",
      client_id: "s01-app",
      redirect_uri: "http://127.0.0.1:8000/api/v1/auth/callback",
      allowed_origin: "http://127.0.0.1:8000",
      post_login_path: "/",
      post_logout_path: "/",
      session_ttl_seconds: 28800,
      cookie_name: "el_session",
      cookie_secure: false,
      cookie_samesite: "lax",
    }
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse(config))
    vi.stubGlobal("fetch", fetchMock)

    expect(await getIdentityConfig()).toEqual(config)
    expect(fetchMock.mock.calls[0][0]).toBe("/api/v1/auth/config")
  })

  it("maps an unauthenticated 401 to a null session", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(jsonResponse({ detail: "none" }, 401)))
    expect(await getCurrentSession()).toBeNull()
  })

  it("returns the verified principal for an active session", async () => {
    const principal = {
      enabled: true,
      authenticated: true,
      owner_id: "own_abc",
      issuer: "http://127.0.0.1:8001",
      subject: "synthetic-owner-a",
    }
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(jsonResponse(principal)))
    expect(await getCurrentSession()).toEqual(principal)
  })

  it("posts a same-origin logout request", async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ authenticated: false }))
    vi.stubGlobal("fetch", fetchMock)

    await logoutIdentity()

    const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit]
    expect(url).toBe("/api/v1/auth/logout")
    expect(init.method).toBe("POST")
    expect(init.credentials).toBe("same-origin")
  })
})
