/// <reference types="node" />
import { readFileSync } from "node:fs"
import { describe, expect, it } from "vitest"

// Vite's Tailwind plugin turns `?raw` into an empty string here, so pin the
// committed source file directly instead of the transformed module.
const css = readFileSync(new URL("./index.css", import.meta.url), "utf8")

const TOKENS = {
  canvas: "#FAFAFA",
  card: "#FFFFFF",
  secondary: "#F4F4F5",
  ink: "#18181B",
  inkSecondary: "#52525B",
  rule: "#E4E4E7",
  active: "#4F46E5",
  activeTint: "#EEF2FF",
  success: "#16A34A",
  danger: "#DC2626",
} as const

const PROPERTIES = [
  "--canvas",
  "--card",
  "--surface-secondary",
  "--ink",
  "--ink-secondary",
  "--rule",
  "--active",
  "--active-tint",
  "--success",
  "--danger",
] as const

describe("Modern Editorial theme tokens", () => {
  it("declares every exact palette value from DESIGN.md section 2", () => {
    for (const [name, hex] of Object.entries(TOKENS)) {
      expect(css, `${name} must be ${hex}`).toContain(hex)
    }
  })

  it("names the semantic custom properties the shell consumes", () => {
    for (const property of PROPERTIES) {
      expect(css, `${property} must exist`).toContain(property)
    }
  })

  it("keeps 8 px controls and 12 px panels as explicit tokens", () => {
    expect(css).toContain("--radius-button: 0.5rem")
    expect(css).toContain("--radius-panel: 0.75rem")
  })

  it("removes the retired olive and paper palette", () => {
    expect(css).not.toContain("#4C643C")
    expect(css).not.toContain("#F7F5EF")
  })

  it("maps legacy Tailwind aliases onto the new palette", () => {
    expect(css).toContain("--color-background: var(--canvas)")
    expect(css).toContain("--color-foreground: var(--ink)")
    expect(css).toContain("--color-border: var(--rule)")
    expect(css).toContain("--color-ring: var(--active)")
  })
})
