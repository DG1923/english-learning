import type { ReactNode } from "react"

interface AppNavProps {
  currentPath: string
  /** Normal-flow slot for the identity control (renders nothing when off). */
  children?: ReactNode
}

const LINKS = [
  { href: "/", label: "Shadowing", match: "shadowing" },
  { href: "/voice", label: "Voice", match: "voice" },
  { href: "/vocabulary", label: "Vocabulary", match: "vocabulary" },
] as const

function currentSection(path: string): string {
  if (path.startsWith("/vocabulary")) {
    return "vocabulary"
  }
  if (path.startsWith("/voice")) {
    return "voice"
  }
  return "shadowing"
}

export function AppNav({ currentPath, children }: AppNavProps) {
  const active = currentSection(currentPath)

  return (
    <header
      data-testid="app-nav"
      className="sticky top-0 z-40 border-b border-border bg-background/90 backdrop-blur-md"
    >
      <div className="mx-auto flex min-h-16 w-full max-w-6xl flex-wrap items-center justify-between gap-x-3 gap-y-1 px-3 py-2 sm:px-6 md:px-8">
        <a
          href="/"
          className="shrink-0 whitespace-nowrap text-[13px] font-semibold tracking-tight text-foreground sm:text-sm"
        >
          English Learning
        </a>
        <nav
          aria-label="Primary"
          className="flex min-w-0 items-center gap-0.5 sm:gap-1"
        >
          {LINKS.map((link) => {
            const isActive = link.match === active
            return (
              <a
                key={link.href}
                data-testid={`nav-${link.match}`}
                href={link.href}
                aria-current={isActive ? "page" : undefined}
                className={
                  isActive
                    ? "inline-flex min-h-10 items-center whitespace-nowrap rounded-lg bg-accent px-2.5 text-[13px] font-medium text-accent-foreground sm:px-3 sm:text-sm"
                    : "inline-flex min-h-10 items-center whitespace-nowrap rounded-lg px-2.5 text-[13px] text-muted-foreground hover:bg-accent hover:text-accent-foreground sm:px-3 sm:text-sm"
                }
              >
                {link.label}
              </a>
            )
          })}
        </nav>
        {children && <div className="ml-auto flex items-center">{children}</div>}
      </div>
    </header>
  )
}
