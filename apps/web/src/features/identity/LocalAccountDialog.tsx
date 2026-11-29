import { useEffect, useRef, useState, type FormEvent } from "react"
import { authenticateLocal, LOGIN_HREF } from "./api"
import { rememberReturnTarget } from "./returnTarget"
import type { IdentitySession } from "./types"

interface LocalAccountDialogProps {
  oidcEnabled: boolean
  onAuthenticated: (session: IdentitySession) => void
  onClose: () => void
}

const fieldClass = "mt-1 block min-h-11 w-full rounded-lg border border-rule bg-background px-3 text-base focus-visible:outline-2 focus-visible:outline-active"

export function LocalAccountDialog({ oidcEnabled, onAuthenticated, onClose }: LocalAccountDialogProps) {
  const dialog = useRef<HTMLDialogElement>(null)
  const usernameField = useRef<HTMLInputElement>(null)
  const [mode, setMode] = useState<"login" | "register">("login")
  const [showPassword, setShowPassword] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState("")

  useEffect(() => {
    const modal = dialog.current
    modal?.showModal()
    usernameField.current?.focus()
    return () => modal?.close()
  }, [])

  function dismiss() {
    if (busy) return
    dialog.current?.close()
    onClose()
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (busy) return
    const fields = new FormData(event.currentTarget)
    const username = fields.get("username")
    const password = fields.get("password")
    if (typeof username !== "string" || typeof password !== "string") return
    if (mode === "register" && fields.get("confirmation") !== password) {
      setError("Passwords do not match.")
      return
    }
    setBusy(true)
    setError("")
    try {
      onAuthenticated(await authenticateLocal(mode, username, password))
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : "Account service is unavailable. Try again.")
    } finally {
      setBusy(false)
    }
  }

  return (
    <dialog ref={dialog} aria-labelledby="local-account-title" onCancel={(event) => { event.preventDefault(); dismiss() }} className="m-auto max-h-[calc(100dvh-2rem)] w-[calc(100%_-_2rem)] max-w-md overflow-y-auto rounded-xl border border-rule bg-card p-5 text-ink shadow-xl backdrop:bg-black/35 sm:p-7">
      <button type="button" aria-label="Close dialog" disabled={busy} onClick={dismiss} className="absolute right-2 top-2 size-11 rounded-lg text-xl hover:bg-muted">×</button>
      <h2 id="local-account-title" className="pr-11 font-serif text-2xl">Welcome to English Learning</h2>
      <div role="group" aria-label="Account action" className="mt-4 grid grid-cols-2 gap-1 rounded-lg bg-muted p-1 text-sm">
        {(["login", "register"] as const).map((item) => (
          <button key={item} type="button" disabled={busy} aria-pressed={mode === item} onClick={() => { setMode(item); setError(""); setShowPassword(false) }} className="min-h-11 rounded-lg px-2 aria-pressed:bg-card aria-pressed:font-semibold aria-pressed:text-active">
            {item === "login" ? "Sign in" : "Create account"}
          </button>
        ))}
      </div>
      <form key={mode} onSubmit={submit} className="mt-4 space-y-4 text-sm">
        <label className="block">Username<input ref={usernameField} name="username" autoComplete="username" required maxLength={64} className={fieldClass} /></label>
        <div>
          <label htmlFor="local-account-password">Password</label>
          <div className="flex items-end gap-2">
            <input id="local-account-password" name="password" type={showPassword ? "text" : "password"} autoComplete={mode === "register" ? "new-password" : "current-password"} required minLength={mode === "register" ? 12 : undefined} className={fieldClass} />
            <button type="button" onClick={() => setShowPassword((value) => !value)} className="min-h-11 shrink-0 rounded-lg border border-rule px-3">{showPassword ? "Hide" : "Show"}</button>
          </div>
        </div>
        {mode === "register" ? <label className="block">Confirm password<input name="confirmation" type="password" autoComplete="new-password" required className={fieldClass} /></label> : null}
        {error ? <p role="alert" className="rounded-lg bg-red-50 p-3 text-red-800">{error}</p> : null}
        <button type="submit" disabled={busy} className="min-h-11 w-full rounded-lg bg-active text-white disabled:opacity-60">{busy ? "Please wait…" : mode === "login" ? "Sign in" : "Create account"}</button>
      </form>
      <div className="mt-3 flex flex-wrap justify-center gap-2 text-sm">
        {oidcEnabled && !busy ? <a href={LOGIN_HREF} onClick={() => rememberReturnTarget(window.location.pathname)} className="inline-flex min-h-11 items-center px-2 text-active">Sign in with existing provider</a> : null}
        <button type="button" disabled={busy} onClick={dismiss} className="min-h-11 px-2 text-ink-secondary">Continue as guest</button>
      </div>
    </dialog>
  )
}
