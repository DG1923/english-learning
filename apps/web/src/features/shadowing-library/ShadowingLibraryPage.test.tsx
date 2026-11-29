/// <reference types="node" />
import { describe, expect, it } from "vitest"
import { createElement } from "react"
import { renderToStaticMarkup } from "react-dom/server"
import { ShadowingLibraryPage } from "./ShadowingLibraryPage"

function render(identityEnabled: boolean, authenticated: boolean): string {
  return renderToStaticMarkup(
    createElement(ShadowingLibraryPage, {
      identityEnabled,
      session: authenticated
        ? {
            enabled: true,
            authenticated: true,
            owner_id: "own_synthetic",
            issuer: "synthetic",
            subject: "synthetic",
          }
        : null,
    }),
  )
}

describe("S09 library states", () => {
  it("shows an honest signed-out state without a saved-list fetch", () => {
    const html = render(false, false)
    expect(html).toContain('data-testid="library-signed-out"')
    expect(html).toContain("Sign in to save videos and track progress")
    expect(html).toContain('data-testid="library-url-input"')
    expect(html).toContain('data-testid="library-start"')
    expect(html).not.toContain('data-testid="library-list"')
  })

  it("never renders Stitch fixture metrics or invented metadata", () => {
    const html = render(true, false)
    for (const value of ["25", "42", "138", "01:21", "B1", "B2", "6 Videos", "138 Lines"]) {
      expect(html, value).not.toContain(value)
    }
    expect(html).toContain("Level and duration are not provided by the transcript API")
  })
})
