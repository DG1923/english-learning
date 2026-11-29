import { useEffect, useState } from "react"
import { AppNav } from "@/components/app-nav"
import { ShadowingLibraryPage } from "@/features/shadowing-library/ShadowingLibraryPage"
import { ShadowingPage } from "@/features/shadowing/ShadowingPage"
import { parseShadowingDeepLink } from "@/features/shadowing/shadowingDeepLink"
import { VocabularyPage } from "@/features/vocabulary/VocabularyPage"
import { VoicePage } from "@/features/voice/VoicePage"
import { IdentityControl } from "@/features/identity/IdentityControl"
import { LocalAccountDialog } from "@/features/identity/LocalAccountDialog"
import { consumeReturnTarget, rememberReturnTarget } from "@/features/identity/returnTarget"
import { LOGIN_HREF } from "@/features/identity/api"
import { useIdentity } from "@/features/identity/useIdentity"
import { DashboardPage } from "@/features/dashboard/DashboardPage"
import { isShadowingLibraryEnabled, isVocabularyEnabled } from "@/lib/features"

function CoursesPage() {
  return (
    <main
      data-testid="page-courses"
      className="mx-auto w-full max-w-[1200px] px-3 py-10 sm:px-6"
    >
      <h1 className="font-reading text-3xl text-ink">Courses</h1>
      <p className="mt-3 max-w-[70ch] font-reading text-[17px] leading-relaxed text-ink-secondary">
        No courses are available yet. Course material will appear here when a
        real course source is connected.
      </p>
    </main>
  )
}

function VocabularyUnavailablePage() {
  return (
    <main
      data-testid="vocab-unavailable"
      className="mx-auto w-full max-w-[1200px] px-3 py-10 sm:px-6"
    >
      <h1 className="font-reading text-3xl text-ink">Vocabulary</h1>
      <p className="mt-3 max-w-[70ch] font-reading text-[17px] leading-relaxed text-ink-secondary">
        Vocabulary is not enabled in this deployment. There is no study data to
        show yet.
      </p>
    </main>
  )
}

function currentPath() {
  if (typeof window === "undefined") return "/"
  const { pathname, search } = window.location
  // Older Studio bookmarks used the root URL with a video query.
  if (pathname === "/" && parseShadowingDeepLink(search).videoId) return "/shadowing"
  return pathname
}

export default function App() {
  const [path, setPath] = useState(currentPath)

  useEffect(() => {
    const onPop = () => setPath(currentPath())
    window.addEventListener("popstate", onPop)
    return () => window.removeEventListener("popstate", onPop)
  }, [])

  const vocabularyEnabled = isVocabularyEnabled()
  const libraryEnabled = isShadowingLibraryEnabled()
  const identity = useIdentity()
  const [accountDialogOpen, setAccountDialogOpen] = useState(false)
  const localAccountEnabled = identity.config?.local_enabled === true
  const identityEnabled = identity.config?.enabled === true || localAccountEnabled
  const openLocalAccount = localAccountEnabled ? () => setAccountDialogOpen(true) : undefined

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

  const shadowingPage = (
    <ShadowingPage
      identityEnabled={identityEnabled}
      session={identity.session}
    />
  )
  let page = shadowingPage
  if (path === "/" || path.startsWith("/dashboard")) {
    page = (
      <DashboardPage
        identityEnabled={identityEnabled}
        session={identity.session}
        vocabularyEnabled={vocabularyEnabled}
        libraryEnabled={libraryEnabled}
      />
    )
  } else if (path.startsWith("/courses")) {
    page = <CoursesPage />
  } else if (path.startsWith("/vocabulary")) {
    page = vocabularyEnabled ? (
      <VocabularyPage
        identityEnabled={identityEnabled}
        session={identity.session}
        onLocalSignIn={openLocalAccount}
      />
    ) : (
      <VocabularyUnavailablePage />
    )
  } else if (path.startsWith("/shadowing/library") && libraryEnabled) {
    page = (
      <ShadowingLibraryPage
        identityEnabled={identityEnabled}
        session={identity.session}
      />
    )
  } else if (path.startsWith("/voice")) {
    page = !identity.config ? (
      <main className="mx-auto max-w-[1200px] p-6" role="status">Checking Voice access…</main>
    ) : identityEnabled && !identity.session?.authenticated ? (
      <main className="mx-auto max-w-[1200px] space-y-4 p-6">
        <h1 className="font-reading text-3xl">Voice Practice</h1>
        <p>Sign in to start a voice session.</p>
        {openLocalAccount ? (
          <button type="button" onClick={openLocalAccount} className="min-h-11 rounded-md bg-active px-4 text-white">Sign in to practice</button>
        ) : (
          <a href={LOGIN_HREF} onClick={() => rememberReturnTarget("/voice")} className="inline-flex min-h-11 items-center rounded-md bg-active px-4 text-white">Sign in to practice</a>
        )}
      </main>
    ) : <VoicePage />
  }

  const identityControl = identity.config && identityEnabled ? (
    <IdentityControl
      config={identity.config}
      session={identity.session}
      onSignOut={identity.signOut}
      onLocalSignIn={openLocalAccount}
    />
  ) : null

  // One shell for every route. The identity control stays in normal document
  // flow, never as a fixed overlay covering the primary nav.
  return (
    <>
      <AppNav currentPath={path}>{identityControl}</AppNav>
      {page}
      {accountDialogOpen && localAccountEnabled ? (
        <LocalAccountDialog
          oidcEnabled={identity.config?.enabled === true}
          onClose={() => setAccountDialogOpen(false)}
          onAuthenticated={(session) => { identity.setSession(session); setAccountDialogOpen(false) }}
        />
      ) : null}
    </>
  )
}
