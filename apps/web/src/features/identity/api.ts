import type { IdentityConfig, IdentitySession } from "./types"

export const LOGIN_HREF = "/api/v1/auth/login"

export async function authenticateLocal(mode: "register" | "login", username: string, password: string): Promise<IdentitySession> {
  const response = await fetch(`/api/v1/auth/local/${mode}`, {
    method: "POST",
    credentials: "same-origin",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  })
  if (response.status === 409) throw new Error("That username is already registered.")
  if (response.status === 401) throw new Error("Sign-in failed. Check your username and password.")
  if (response.status === 400 || response.status === 422) throw new Error("Use a username of 3–64 characters and a password of at least 12 characters and at most 128 bytes.")
  if (!response.ok) throw new Error("Account service is unavailable. Try again.")
  const session = await getCurrentSession()
  if (!session?.authenticated) throw new Error("Your session could not be started. Try again.")
  return session
}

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
export async function logoutIdentity(local = false): Promise<void> {
  const response = await fetch(local ? "/api/v1/auth/local/logout" : "/api/v1/auth/logout", {
    method: "POST",
    credentials: "same-origin",
    headers: { "Content-Type": "application/json" },
    body: "{}",
  })
  if (!response.ok) {
    throw new Error(`Sign out failed (${response.status})`)
  }
}
