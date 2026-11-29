// HTTP helpers for the voice practice feature (Task 17).
// Wraps the Task 14 backend endpoints.

export type MissionBriefingLike = {
  topic?: string
  target_phrases?: string[]
  targetPhrases?: string[]
  phrases?: string[]
  habit_focus?: string | null
  habitFocus?: string | null
}

export type StartSessionResult = {
  session_id: string
  sessionId: string
  owner_token: string
  briefing: MissionBriefingLike
  topic?: string
  target_phrases?: string[]
  habit_focus?: string | null
}

// Issue #87: an opaque capability bound to this tab (sessionStorage is per-tab,
// survives reload/navigation, and is never shared with other tabs). It is not
// an identity and is never derived from the caller-supplied user id.
const OWNER_TOKEN_KEY = "voice.session.owner_token"

export function getVoiceOwnerToken(): string {
  try {
    if (typeof window === "undefined" || !window.sessionStorage) return ""
    return window.sessionStorage.getItem(OWNER_TOKEN_KEY) ?? ""
  } catch {
    return ""
  }
}

export function setVoiceOwnerToken(token: string): void {
  if (!token) return
  try {
    if (typeof window === "undefined" || !window.sessionStorage) return
    window.sessionStorage.setItem(OWNER_TOKEN_KEY, token)
  } catch {
    // Storage may be disabled; the in-memory ref still scopes this tab.
  }
}

function normalizeBriefing(data: any): MissionBriefingLike {
  const briefing = data?.briefing ?? data?.missionBriefing ?? data?.mission_briefing ?? data
  return {
    topic: briefing?.topic ?? briefing?.topic_id ?? briefing?.topicId,
    target_phrases:
      briefing?.target_phrases ??
      briefing?.targetPhrases ??
      briefing?.phrases ??
      briefing?.targetPhrase ??
      [],
    targetPhrases:
      briefing?.target_phrases ??
      briefing?.targetPhrases ??
      briefing?.phrases ??
      [],
    phrases:
      briefing?.target_phrases ??
      briefing?.targetPhrases ??
      briefing?.phrases ??
      [],
    habit_focus:
      briefing?.habit_focus ?? briefing?.habitFocus ?? briefing?.habit ?? null,
    habitFocus:
      briefing?.habit_focus ?? briefing?.habitFocus ?? briefing?.habit ?? null,
  }
}

export type LivekitTokenResult = {
  token: string
  url: string
  room: string
  identity: string
}

export async function fetchLivekitToken(
  sessionId: string,
  userId: string = "default",
): Promise<LivekitTokenResult> {
  const response = await fetch("/api/livekit/token", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ user_id: userId, room: sessionId }),
  })
  if (!response.ok) {
    throw new Error(await parseError(response))
  }
  const data = (await response.json()) as any
  return {
    token: data?.token ?? "",
    url: data?.url ?? "",
    room: data?.room ?? sessionId,
    identity: data?.identity ?? "",
  }
}

export const fetchToken = fetchLivekitToken
export const getLivekitToken = fetchLivekitToken

async function parseError(response: Response): Promise<string> {
  let detail = `Request failed (${response.status})`
  try {
    const body = (await response.json()) as { detail?: string; message?: string }
    if (body?.detail) detail = body.detail
    else if (body?.message) detail = body.message
  } catch {
    // keep default
  }
  return detail
}

export async function startVoiceSession(input?: any): Promise<StartSessionResult> {
  let userId = "default"
  let topicId = "travel"
  let ownerToken = ""
  if (typeof input === "string") {
    userId = input
    if (arguments.length > 1) {
      topicId = (arguments as any)[1]
    }
  } else if (input && typeof input === "object") {
    userId =
      input.user_id ??
      input.userId ??
      input.user ??
      input.username ??
      userId
    topicId =
      input.topic_id ??
      input.topicId ??
      input.topic ??
      input.topicID ??
      topicId
    if (typeof input.owner_token === "string") ownerToken = input.owner_token
  }
  if (!ownerToken) ownerToken = getVoiceOwnerToken()

  const body: Record<string, unknown> = { user_id: userId, topic_id: topicId }
  if (ownerToken) body.owner_token = ownerToken
  const response = await fetch("/api/voice/sessions", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  })
  if (!response.ok) {
    throw new Error(await parseError(response))
  }
  const data = (await response.json()) as any
  const sessionId =
    data?.session_id ?? data?.sessionId ?? data?.id ?? data?.session?.id ?? ""
  // The server issues the capability; a legacy/mock response without one falls
  // back to the token we already presented so end stays owner-scoped.
  const granted =
    typeof data?.owner_token === "string" && data.owner_token
      ? data.owner_token
      : ownerToken
  setVoiceOwnerToken(granted)
  const briefing = normalizeBriefing(data)
  return {
    session_id: sessionId,
    sessionId,
    owner_token: granted,
    briefing,
    topic: briefing.topic,
    target_phrases: briefing.target_phrases,
    habit_focus: briefing.habit_focus,
  }
}

// Aliases
export const startSession = startVoiceSession
export const createSession = startVoiceSession
export const beginSession = startVoiceSession
export const startVoice = startVoiceSession

export async function endVoiceSession(sessionId: string, ownerToken?: string): Promise<any> {
  const token = ownerToken || getVoiceOwnerToken()
  const response = await fetch(`/api/voice/sessions/${encodeURIComponent(sessionId)}/end`, {
    method: "POST",
    headers: token ? { "Content-Type": "application/json" } : undefined,
    body: token ? JSON.stringify({ owner_token: token }) : undefined,
  })
  if (!response.ok) {
    throw new Error(await parseError(response))
  }
  return response.json().catch(() => ({ session_id: sessionId, ended: true }))
}

export function beaconEndVoiceSession(sessionId: string, ownerToken?: string): void {
  const url = `/api/voice/sessions/${encodeURIComponent(sessionId)}/end`
  const token = ownerToken || getVoiceOwnerToken()
  if (token && typeof Blob !== "undefined") {
    // sendBeacon cannot set headers; a JSON Blob is same-origin and carries the
    // capability so leaving Voice Practice ends only this tab's own session.
    navigator.sendBeacon(
      url,
      new Blob([JSON.stringify({ owner_token: token })], { type: "application/json" }),
    )
    return
  }
  navigator.sendBeacon(url)
}

export const endSession = endVoiceSession
export const finishSession = endVoiceSession
export const endVoice = endVoiceSession
export const stopSession = endVoiceSession

export async function fetchScorecard(sessionId: string): Promise<any> {
  const response = await fetch(`/api/xray/${encodeURIComponent(sessionId)}`)
  if (!response.ok) {
    throw new Error(await parseError(response))
  }
  const data = (await response.json()) as any
  if (data && !data.session_id && !data.sessionId) {
    data.session_id = sessionId
  }
  return data
}

export const fetchXRay = fetchScorecard
export const fetchXray = fetchScorecard
export const getXray = fetchScorecard
export const getScorecard = fetchScorecard
export const loadScorecard = fetchScorecard
export const fetchXRayScorecard = fetchScorecard

// Re-export audio upload helper name for convenience.
import { uploadTurnAudio } from "@/lib/speech/webSpeech"

export { uploadTurnAudio }

export default {
  startVoiceSession,
  startSession,
  createSession,
  beginSession,
  endVoiceSession,
  endSession,
  finishSession,
  fetchScorecard,
  fetchXRay,
  fetchXray,
  uploadTurnAudio,
}
