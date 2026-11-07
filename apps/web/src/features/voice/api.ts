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
  briefing: MissionBriefingLike
  topic?: string
  target_phrases?: string[]
  habit_focus?: string | null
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
  }

  const response = await fetch("/api/voice/sessions", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ user_id: userId, topic_id: topicId }),
  })
  if (!response.ok) {
    throw new Error(await parseError(response))
  }
  const data = (await response.json()) as any
  const sessionId =
    data?.session_id ?? data?.sessionId ?? data?.id ?? data?.session?.id ?? ""
  const briefing = normalizeBriefing(data)
  return {
    session_id: sessionId,
    sessionId,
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

export async function endVoiceSession(sessionId: string): Promise<any> {
  const response = await fetch(`/api/voice/sessions/${encodeURIComponent(sessionId)}/end`, {
    method: "POST",
  })
  if (!response.ok) {
    throw new Error(await parseError(response))
  }
  return response.json().catch(() => ({ session_id: sessionId, ended: true }))
}

export function beaconEndVoiceSession(sessionId: string): void {
  navigator.sendBeacon(`/api/voice/sessions/${encodeURIComponent(sessionId)}/end`)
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
