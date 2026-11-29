import { useState } from "react"
import { LOGIN_HREF } from "./api"
import { rememberReturnTarget } from "./returnTarget"
import type { IdentityConfig, IdentitySession } from "./types"

interface IdentityControlProps {
  config: IdentityConfig
  session: IdentitySession | null
  onSignOut: () => Promise<void>
  onLocalSignIn?: () => void
}

/** Small, route-independent control; hidden entirely when identity is off. */
export function IdentityControl({ config, session, onSignOut, onLocalSignIn }: IdentityControlProps) {
  const [busy, setBusy] = useState(false)
  if (!config.enabled && !config.local_enabled) return null

  if (session?.authenticated) {
    return (
      <div
        data-testid="identity-control"
        data-authenticated="true"
        className="flex items-center gap-2 text-xs text-muted-foreground"
      >
        <span data-testid="identity-owner" title={session.subject}>
          {session.issuer === "local" ? session.subject : session.owner_id.slice(0, 12)}
        </span>
        <button
          type="button"
          data-testid="identity-signout"
          disabled={busy}
          className="rounded-md border px-2 py-1 hover:bg-accent"
          onClick={async () => {
            setBusy(true)
            try {
              await onSignOut()
            } finally {
              setBusy(false)
            }
          }}
        >
          Sign out
        </button>
      </div>
    )
  }

  if (onLocalSignIn) {
    return <button type="button" data-testid="identity-signin" onClick={onLocalSignIn} className="min-h-11 rounded-md border px-3 text-sm hover:bg-accent">Sign in</button>
  }

  return (
    <div data-testid="identity-control" data-authenticated="false">
      <a
        data-testid="identity-signin"
        href={LOGIN_HREF}
        onClick={() => rememberReturnTarget(window.location.pathname)}
        className="rounded-md border px-2 py-1 text-xs hover:bg-accent"
      >
        Sign in
      </a>
    </div>
  )
}
