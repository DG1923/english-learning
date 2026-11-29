/// <reference types="node" />
import { readFileSync } from "node:fs"
import { afterEach, describe, expect, it, vi } from "vitest"
import { createElement } from "react"
import { renderToStaticMarkup } from "react-dom/server"

vi.mock("@/features/shadowing/ShadowingPage", () => ({
  ShadowingPage: () => createElement("div", { "data-testid": "page-shadowing" }),
}))
vi.mock("@/features/shadowing-library/ShadowingLibraryPage", () => ({
  ShadowingLibraryPage: () =>
    createElement("div", { "data-testid": "page-shadowing-library" }),
}))
vi.mock("@/features/voice/VoicePage", () => ({
  VoicePage: () => createElement("div", { "data-testid": "page-voice" }),
}))
vi.mock("@/features/vocabulary/VocabularyPage", () => ({
  VocabularyPage: () => createElement("div", { "data-testid": "page-vocabulary" }),
}))
const { mockIdentity } = vi.hoisted(() => ({ mockIdentity: vi.fn() }))
vi.mock("@/features/identity/useIdentity", () => ({ useIdentity: mockIdentity }))
vi.mock("@/features/identity/IdentityControl", () => ({
  IdentityControl: () => createElement("div", { "data-testid": "identity-control" }),
}))

import App from "./App"

function renderAt(
  path: string,
  vocabularyEnabled = false,
  libraryEnabled = false,
  search = "",
): string {
  if (!mockIdentity.getMockImplementation()) {
    mockIdentity.mockReturnValue({ config: { enabled: false }, session: null, signOut: vi.fn() })
  }
  vi.stubGlobal("window", {
    location: { pathname: path, search },
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
  })
  vi.stubEnv("VITE_ENABLE_VOCABULARY", vocabularyEnabled ? "true" : "")
  vi.stubEnv("VITE_ENABLE_SHADOWING_LIBRARY", libraryEnabled ? "true" : "")
  return renderToStaticMarkup(createElement(App))
}

afterEach(() => {
  mockIdentity.mockReset()
  vi.unstubAllEnvs()
  vi.unstubAllGlobals()
})

describe("App shell route selection", () => {
  it("uses the Dashboard at home and preserves canonical and legacy Studio URLs", () => {
    expect(renderAt("/")).toContain('data-testid="page-dashboard"')
    expect(renderAt("/", false, false, "?video=invalid")).toContain('data-testid="page-dashboard"')
    for (const html of [renderAt("/shadowing"), renderAt("/", false, false, "?video=6C-xmYnZ_Rc&line=2")]) {
      expect(html).toContain('data-testid="page-shadowing"')
      expect(html.match(/data-testid="app-nav"/g)).toHaveLength(1)
      expect(html).toContain('data-testid="nav-shadowing" href="/shadowing" aria-current="page"')
      expect(html.match(/aria-current="page"/g)).toHaveLength(1)
    }
  })

  it("renders Voice for /voice and /voice/recap without touching voice internals", () => {
    for (const path of ["/voice", "/voice/recap"]) {
      const html = renderAt(path)
      expect(html, path).toContain('data-testid="page-voice"')
      expect(html).not.toContain('data-testid="page-shadowing"')
    }
  })

  it("offers guest sign-in before mounting the signed-in Voice workspace", () => {
    mockIdentity.mockReturnValue({ config: { enabled: false, local_enabled: true }, session: null })
    const guest = renderAt("/voice")
    expect(guest).toContain("Sign in to practice")
    expect(guest).not.toContain('data-testid="page-voice"')
    mockIdentity.mockReturnValue({ config: { enabled: false, local_enabled: true }, session: { authenticated: true } })
    expect(renderAt("/voice")).toContain('data-testid="page-voice"')
  })

  it("renders Vocabulary only when its existing flag is on", () => {
    expect(renderAt("/vocabulary", true)).toContain('data-testid="page-vocabulary"')
    const flagOff = renderAt("/vocabulary", false)
    expect(flagOff).not.toContain('data-testid="page-vocabulary"')
    expect(flagOff).toContain('data-testid="vocab-unavailable"')
  })

  it("gives Dashboard three real cards and Courses an honest empty destination", () => {
    const dashboard = renderAt("/dashboard")
    expect(dashboard).toContain('data-testid="page-dashboard"')
    expect(dashboard.match(/data-testid="dashboard-card-/g)).toHaveLength(3)
    expect(dashboard).toContain('data-testid="vocab-unavailable"')
    expect(dashboard).toContain('data-testid="shadowing-unavailable"')
    expect(dashboard).toContain('data-testid="course-empty"')
    expect(dashboard).toContain('href="/voice"')
    expect(dashboard).toContain('data-testid="dashboard-youtube-input"')
    expect(dashboard).toContain('data-testid="dashboard-practice-youtube"')

    const courses = renderAt("/courses")
    expect(courses).toContain('data-testid="page-courses"')
    expect(courses).toContain("No courses are available yet")

    for (const html of [dashboard, courses]) {
      expect(html).not.toContain("25")
      expect(html).not.toContain("42")
      expect(html).not.toContain("01:21")
      expect(html).not.toContain("Chapter 2")
      expect(html).toContain('data-testid="app-nav"')
    }
  })

  it("routes /shadowing/library behind the additive flag without breaking Studio paths", () => {
    const enabled = renderAt("/shadowing/library", false, true)
    expect(enabled).toContain('data-testid="page-shadowing-library"')
    expect(enabled).not.toContain('data-testid="page-shadowing"')
    expect(enabled).toContain('aria-current="page"')

    const fallback = renderAt("/shadowing/library", false, false)
    expect(fallback).toContain('data-testid="page-shadowing"')
    expect(fallback).not.toContain('data-testid="page-shadowing-library"')

    const studio = renderAt("/shadowing", false, true)
    expect(studio).toContain('data-testid="page-shadowing"')
    expect(studio).not.toContain('data-testid="page-shadowing-library"')
  })

  it("keeps the one-time identity return-target effect in the shell", () => {
    const source = readFileSync(new URL("./App.tsx", import.meta.url), "utf8")
    expect(source).toContain("consumeReturnTarget()")
    expect(source).toContain('addEventListener("popstate", onPop)')
  })
})
