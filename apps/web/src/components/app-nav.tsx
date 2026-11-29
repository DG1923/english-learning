import type { ReactNode } from "react"

export const NAV_ITEMS = [
  { key: "dashboard", href: "/dashboard", label: "Dashboard" },
  { key: "voice", href: "/voice", label: "Voice" },
  { key: "shadowing", href: "/shadowing", label: "Shadowing" },
  { key: "vocabulary", href: "/vocabulary", label: "Vocabulary" },
  { key: "courses", href: "/courses", label: "Courses" },
] as const

export type NavKey = (typeof NAV_ITEMS)[number]["key"]

/** Maps legacy and nested paths onto their single shell destination. */
export function currentSection(path: string): NavKey {
  if (path === "/" || path.startsWith("/dashboard")) return "dashboard"
  if (path.startsWith("/voice")) return "voice"
  if (path.startsWith("/shadowing")) return "shadowing"
  if (path.startsWith("/vocabulary")) return "vocabulary"
  if (path.startsWith("/courses")) return "courses"
  return "shadowing"
}

interface AppNavProps {
  currentPath: string
  /** Normal-flow slot for the identity control (renders nothing when off). */
  children?: ReactNode
}

export function AppNav({ currentPath, children }: AppNavProps) {
  const active = currentSection(currentPath)

  return (
    <header
      data-testid="app-nav"
      className="sticky top-0 z-40 border-b border-rule bg-canvas/95 backdrop-blur-sm"
    >
      <div className="mx-auto flex min-h-16 w-full max-w-[1200px] flex-wrap items-center justify-between gap-x-3 gap-y-1 px-3 py-2 sm:px-6">
        <a
          href="/"
          className="inline-flex min-h-11 items-center whitespace-nowrap font-reading text-[15px] font-semibold tracking-tight text-ink"
        >
          English Learning
        </a>
        <nav
          aria-label="Primary"
          className="flex min-w-0 flex-wrap items-center gap-0.5 sm:gap-1"
        >
          {NAV_ITEMS.map((item) => {
            const isActive = item.key === active
            return (
              <a
                key={item.key}
                data-testid={`nav-${item.key}`}
                href={item.href}
                aria-current={isActive ? "page" : undefined}
                className={
                  isActive
                    ? "inline-flex min-h-11 min-w-11 items-center justify-center whitespace-nowrap rounded-md bg-active-tint px-3 text-sm font-medium text-active sm:text-[15px]"
                    : "inline-flex min-h-11 min-w-11 items-center justify-center whitespace-nowrap rounded-md px-3 text-sm text-ink-secondary hover:bg-active-tint hover:text-active sm:text-[15px]"
                }
              >
                {item.label}
              </a>
            )
          })}
        </nav>
        {children && <div className="ml-auto flex items-center">{children}</div>}
      </div>
    </header>
  )
}
