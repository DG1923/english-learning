import { useEffect, useState } from "react"
import { AppNav } from "@/components/app-nav"
import { ShadowingPage } from "@/features/shadowing/ShadowingPage"
import { VocabularyPage } from "@/features/vocabulary/VocabularyPage"
import { VoicePage } from "@/features/voice/VoicePage"
import { IdentityControl } from "@/features/identity/IdentityControl"
import { consumeReturnTarget } from "@/features/identity/returnTarget"
import { useIdentity } from "@/features/identity/useIdentity"
import { isVocabularyEnabled } from "@/lib/features"

export default function App() {
  const [path, setPath] = useState(
    typeof window !== "undefined" ? window.location.pathname : "/",
  )

  useEffect(() => {
    const onPop = () => setPath(window.location.pathname)
    window.addEventListener("popstate", onPop)
    return () => window.removeEventListener("popstate", onPop)
  }, [])

  const vocabularyEnabled = isVocabularyEnabled()
  const identity = useIdentity()

  // One-time return marker: a user who signs in from an allowlisted local page
  // lands back there after the OIDC round trip. The backend's fixed safe
  // post_login_path stays the default whenever no marker was set.
  useEffect(() => {
    if (!identity.session?.authenticated) return
    const target = consumeReturnTarget()
    if (!target) return
    if (window.location.pathname !== (identity.config?.post_login_path ?? "/")) return
    window.location.replace(target)
  }, [identity.session?.authenticated, identity.config?.post_login_path])

  let page = <ShadowingPage />
  if (path.startsWith("/vocabulary") && vocabularyEnabled) {
    page = (
      <VocabularyPage
        identityEnabled={identity.config?.enabled ?? false}
        session={identity.session}
      />
    )
  } else if (path.startsWith("/voice")) {
    page = <VoicePage />
  }

  const identityControl = identity.config?.enabled ? (
    <IdentityControl
      config={identity.config}
      session={identity.session}
      onSignOut={identity.signOut}
    />
  ) : null

  // Identity is default-off: the control renders nothing until the backend
  // reports an enabled configuration. It now lives in normal document flow in
  // the shell header, never as a fixed overlay covering the primary nav.
  const content = vocabularyEnabled ? (
    <>
      <AppNav currentPath={path}>{identityControl}</AppNav>
      {page}
    </>
  ) : (
    <>
      {identityControl && (
        <header
          data-testid="identity-header"
          className="sticky top-0 z-50 border-b border-border bg-background/90 px-3 py-2"
        >
          <div className="mx-auto flex w-full max-w-6xl items-center justify-end">
            {identityControl}
          </div>
        </header>
      )}
      {page}
    </>
  )

  return <>{content}</>
}
