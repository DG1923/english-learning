import { useCallback, useEffect, useState } from "react"
import { getCurrentSession, getIdentityConfig, logoutIdentity } from "./api"
import type { IdentityConfig, IdentitySession } from "./types"

export interface IdentityState {
  config: IdentityConfig | null
  session: IdentitySession | null
  signOut: () => Promise<void>
}

/** Reads public config first; only probes /me when identity is actually on. */
export function useIdentity(): IdentityState {
  const [config, setConfig] = useState<IdentityConfig | null>(null)
  const [session, setSession] = useState<IdentitySession | null>(null)

  useEffect(() => {
    let active = true
    getIdentityConfig()
      .then(async (loaded) => {
        if (!active) return
        setConfig(loaded)
        if (loaded.enabled) {
          const current = await getCurrentSession().catch(() => null)
          if (active) setSession(current)
        }
      })
      .catch(() => {
        if (active) setConfig({ enabled: false })
      })
    return () => {
      active = false
    }
  }, [])

  const signOut = useCallback(async () => {
    await logoutIdentity()
    setSession(null)
  }, [])

  return { config, session, signOut }
}
