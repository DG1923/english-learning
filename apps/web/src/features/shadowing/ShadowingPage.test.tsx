import { afterEach, describe, expect, it, vi } from "vitest"
import { createElement } from "react"
import { renderToStaticMarkup } from "react-dom/server"
import type { IdentitySession } from "@/features/identity/types"
import { ShadowingPage } from "./ShadowingPage"

const SESSION: IdentitySession = {
  enabled: true,
  authenticated: true,
  owner_id: "owner_test",
  issuer: "synthetic",
  subject: "test",
}

function renderStudio(libraryEnabled: boolean): string {
  vi.stubEnv("VITE_ENABLE_SHADOWING_LIBRARY", libraryEnabled ? "true" : "")
  return renderToStaticMarkup(
    createElement(ShadowingPage, { identityEnabled: true, session: SESSION }),
  )
}

afterEach(() => {
  vi.unstubAllEnvs()
})

describe("Shadowing Studio library entry", () => {
  it("shows Saved videos only when the additive flag is on", () => {
    expect(renderStudio(true)).toContain('data-testid="shadowing-library-link"')

    const off = renderStudio(false)
    expect(off).not.toContain('data-testid="shadowing-library-link"')
    expect(off).not.toContain("Saved videos")
    // The legacy Studio shell itself is unchanged by the flag.
    expect(off).toContain("Shadowing")
    expect(off).toContain("Load video")
  })
})
