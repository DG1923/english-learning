import { readFileSync } from "node:fs"
import { describe, expect, it } from "vitest"

// Narrow regression pin for the S04 vocabulary pronunciation error text.
// Layer 2 measured #DC2626 on the 10%-danger tint at 4.13:1 (below AA 4.5:1
// for normal text). The fix keeps the danger palette for borders/background
// and uses a darker danger text token instead of changing the palette hue.

type Rgb = { r: number; g: number; b: number }

function cssToken(css: string, name: string) {
  const match = css.match(new RegExp(`${name}:\\s*(#[0-9a-fA-F]{6})`))
  if (!match) throw new Error(`Missing CSS token ${name}`)
  return match[1].toLowerCase()
}

function rgb(hex: string): Rgb {
  return {
    r: Number.parseInt(hex.slice(1, 3), 16),
    g: Number.parseInt(hex.slice(3, 5), 16),
    b: Number.parseInt(hex.slice(5, 7), 16),
  }
}

function blend(foreground: Rgb, background: Rgb, alpha: number): Rgb {
  return {
    r: foreground.r * alpha + background.r * (1 - alpha),
    g: foreground.g * alpha + background.g * (1 - alpha),
    b: foreground.b * alpha + background.b * (1 - alpha),
  }
}

function relativeLuminance({ r, g, b }: Rgb) {
  const channel = (value: number) => {
    const c = value / 255
    return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4
  }
  return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)
}

function contrastRatio(a: Rgb, b: Rgb) {
  const la = relativeLuminance(a)
  const lb = relativeLuminance(b)
  return (Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05)
}

const css = readFileSync(new URL("./vocabulary.css", import.meta.url), "utf8")
const danger = rgb(cssToken(css, "--vocab-danger"))
const dangerText = rgb(cssToken(css, "--vocab-danger-text"))
// bg-[var(--vocab-danger)]/10 composites over the card's white sheet (#fff).
const tintedBackground = blend(danger, rgb("#ffffff"), 0.1)

describe("vocabulary audio-error text contrast", () => {
  it("keeps the danger palette and exceeds WCAG AA 4.5:1 for normal text", () => {
    // Palette semantics preserved: the original danger token is still red.
    expect(danger.r).toBeGreaterThan(danger.g)
    expect(danger.r).toBeGreaterThan(danger.b)
    expect(contrastRatio(dangerText, tintedBackground)).toBeGreaterThan(4.5)
  })

  it("pinpoints the fixed combination rather than passing the old one", () => {
    // The value Layer 2 measured at 4.13:1 must still fail this check.
    expect(contrastRatio(danger, tintedBackground)).toBeLessThan(4.5)
  })
})
