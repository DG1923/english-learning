import { useEffect, useState } from "react"
import { AppNav } from "@/components/app-nav"
import { ShadowingPage } from "@/features/shadowing/ShadowingPage"
import { VocabularyPage } from "@/features/vocabulary/VocabularyPage"
import { VoicePage } from "@/features/voice/VoicePage"
import { IdentityControl } from "@/features/identity/IdentityControl"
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

  const content = vocabularyEnabled ? (
    <>
      <AppNav currentPath={path} />
      {page}
    </>
  ) : (
    page
  )

  // Identity is default-off: the control renders nothing until the backend
  // reports an enabled configuration. Shadowing/catalog pages are unchanged.
  return (
    <>
      {identity.config && (
        <div className="fixed right-2 top-2 z-50 rounded-md bg-background/90 p-1 shadow-sm">
          <IdentityControl
            config={identity.config}
            session={identity.session}
            onSignOut={identity.signOut}
          />
        </div>
      )}
      {content}
    </>
  )
}
