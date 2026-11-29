/// <reference types="node" />
import { describe, expect, it } from "vitest"
import { createElement } from "react"
import { renderToStaticMarkup } from "react-dom/server"
import { DashboardPage } from "./DashboardPage"

function render(options: {
  identity?: boolean
  authenticated?: boolean
  vocabulary?: boolean
  library?: boolean
}): string {
  return renderToStaticMarkup(
    createElement(DashboardPage, {
      identityEnabled: options.identity ?? true,
      session: options.authenticated
        ? {
            enabled: true,
            authenticated: true,
            owner_id: "own_synthetic",
            issuer: "synthetic",
            subject: "synthetic",
          }
        : null,
      vocabularyEnabled: options.vocabulary ?? false,
      libraryEnabled: options.library ?? false,
    }),
  )
}

describe("S08 dashboard", () => {
  it("renders exactly three real summary cards", () => {
    const html = render({})
    expect(html.match(/data-testid="dashboard-card-/g)).toHaveLength(3)
    expect(html).toContain('data-testid="dashboard-card-vocabulary"')
    expect(html).toContain("Vocabulary Due Today")
    expect(html).toContain('data-testid="dashboard-card-courses"')
    expect(html).toContain("Continue Course")
    expect(html).toContain('data-testid="dashboard-card-shadowing"')
    expect(html).toContain("Recent Shadowing")
  })

  it("shows honest not-enabled states with both flags off by default", () => {
    const html = render({})
    expect(html).toContain('data-testid="vocab-unavailable"')
    expect(html).toContain("Vocabulary is not enabled in this deployment")
    expect(html).toContain('data-testid="shadowing-unavailable"')
    expect(html).toContain("Saved videos are not enabled in this deployment")
    expect(html).not.toContain('data-testid="vocab-due-count"')
    expect(html).not.toContain('data-testid="shadowing-resume"')
  })

  it("shows honest signed-out states when the features are enabled", () => {
    const html = render({ vocabulary: true, library: true, authenticated: false })
    expect(html).toContain('data-testid="vocab-signed-out"')
    expect(html).toContain("Sign in to see reviews due for you")
    expect(html).toContain('data-testid="shadowing-signed-out"')
    expect(html).toContain("Sign in to see your recent shadowing")
  })

  it("offers only a real Courses entry and empty state, never invented progress", () => {
    const html = render({})
    expect(html).toContain('data-testid="course-empty"')
    expect(html).toContain("No course in progress")
    expect(html).toContain('data-testid="courses-entry"')
    expect(html).toContain('href="/courses"')
    for (const fixture of ["3 of 8", "25", "42", "01:21", "Chapter 2"]) {
      expect(html, fixture).not.toContain(fixture)
    }
  })

  it("keeps both quick starts real, labeled, and keyboard reachable", () => {
    const html = render({})
    expect(html).toContain('data-testid="dashboard-start-voice"')
    expect(html).toContain('href="/voice"')
    expect(html).toContain('data-testid="dashboard-youtube-input"')
    expect(html).toContain('for="dashboard-youtube-url"')
    expect(html).toContain('data-testid="dashboard-practice-youtube"')
    expect(html).toContain('type="submit"')
    expect(html).not.toContain("footer")
  })
})
