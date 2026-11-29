import type { IdentityConfig, IdentitySession } from "./types"

export const LOGIN_HREF = "/api/v1/auth/login"

export async function getIdentityConfig(): Promise<IdentityConfig> {
  const response = await fetch("/api/v1/auth/config", {
    credentials: "same-origin",
  })
  if (!response.ok) {
    return { enabled: false }
  }
  return (await response.json()) as IdentityConfig
}

export async function getCurrentSession(): Promise<IdentitySession | null> {
  const response = await fetch("/api/v1/auth/me", {
    credentials: "same-origin",
  })
  if (response.status === 401) {
    return null
  }
  if (!response.ok) {
    throw new Error(`Session lookup failed (${response.status})`)
  }
  return (await response.json()) as IdentitySession
}

/** Same-origin POST: the browser supplies Origin; the backend verifies it. */
export async function logoutIdentity(): Promise<void> {
  const response = await fetch("/api/v1/auth/logout", {
    method: "POST",
    credentials: "same-origin",
    headers: { "Content-Type": "application/json" },
    body: "{}",
  })
  if (!response.ok) {
    throw new Error(`Sign out failed (${response.status})`)
  }
}
