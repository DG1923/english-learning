import { describe, expect, it } from "vitest"
import { createElement } from "react"
import { renderToStaticMarkup } from "react-dom/server"
import { AppNav, NAV_ITEMS, currentSection } from "./app-nav"

const EXPECTED_HREFS = ["/dashboard", "/voice", "/shadowing", "/vocabulary", "/courses"]
const EXPECTED_LABELS = ["Dashboard", "Voice", "Shadowing", "Vocabulary", "Courses"]

function navHrefs(html: string): string[] {
  return [...html.matchAll(/data-testid="nav-[a-z]+" href="([^"]+)"/g)].map(
    (match) => match[1],
  )
}

function activeKey(html: string): string | undefined {
  return html.match(/data-testid="nav-([a-z]+)"[^>]*aria-current="page"/)?.[1]
}

describe("AppNav fixed destination order", () => {
  it("renders exactly five links with the required labels and hrefs in order", () => {
    const html = renderToStaticMarkup(
      createElement(AppNav, { currentPath: "/shadowing" }),
    )

    expect(html.match(/data-testid="nav-/g)).toHaveLength(5)
    expect(navHrefs(html)).toEqual(EXPECTED_HREFS)

    let cursor = -1
    for (const label of EXPECTED_LABELS) {
      const next = html.indexOf(label, cursor + 1)
      expect(next, `${label} must appear in exact order`).toBeGreaterThan(cursor)
      cursor = next
    }
  })

  it("marks exactly one destination current for each canonical and legacy path", () => {
    const cases: Array<[string, string]> = [
      ["/dashboard", "dashboard"],
      ["/voice", "voice"],
      ["/voice/recap", "voice"],
      ["/", "dashboard"],
      ["/shadowing", "shadowing"],
      ["/vocabulary", "vocabulary"],
      ["/vocabulary/bank", "vocabulary"],
      ["/courses", "courses"],
      ["/courses/library", "courses"],
    ]

    for (const [path, key] of cases) {
      const html = renderToStaticMarkup(createElement(AppNav, { currentPath: path }))
      expect(html.match(/aria-current="page"/g), path).toHaveLength(1)
      expect(activeKey(html), path).toBe(key)
    }
  })

  it("uses one shared header in normal flow with no footer or teaser copy", () => {
    const html = renderToStaticMarkup(createElement(AppNav, { currentPath: "/voice" }))

    expect(html.match(/<header/g)).toHaveLength(1)
    expect(html).toContain('data-testid="app-nav"')
    expect(html).toContain('aria-label="Primary"')
    expect(html).not.toContain("<footer")
    expect(html).not.toContain("coming soon")
  })

  it("exposes the fixed items and section mapping to App", () => {
    expect(NAV_ITEMS.map((item) => item.key)).toEqual([
      "dashboard",
      "voice",
      "shadowing",
      "vocabulary",
      "courses",
    ])
    expect(currentSection("/")).toBe("dashboard")
    expect(currentSection("/shadowing")).toBe("shadowing")
    expect(currentSection("/voice/recap")).toBe("voice")
    expect(currentSection("/vocabulary/bank")).toBe("vocabulary")
    expect(currentSection("/courses/library")).toBe("courses")
  })
})
