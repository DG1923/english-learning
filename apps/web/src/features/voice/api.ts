// HTTP helpers for the voice practice feature.
// One name per operation; wire shapes are snake_case like the backend.

export type MissionBriefing = {
  topic: string
  target_phrases: string[]
  habit_focus: string | null
}

export type StartSessionResult = {
  session_id: string
  briefing: MissionBriefing
}

export type Scorecard = {
  session_id: string
  sentence_upgrades: Array<{ original: string; upgraded: string }>
  grammar_habits: Array<{ pattern: string; count: number; example: string }>
  pronunciation_redflags: Array<{ word: string; user_ipa: string; target_ipa: string }>
  fluency: { wpm: number; hesitations: number; speaking_seconds: number } | null
  target_phrase_hit_rate: number
}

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

function toBriefing(data: any): MissionBriefing {
  const briefing = data?.briefing ?? {}
  return {
    topic: String(briefing?.topic ?? "travel"),
    target_phrases: Array.isArray(briefing?.target_phrases)
      ? briefing.target_phrases.map(String)
      : [],
    habit_focus: briefing?.habit_focus ?? null,
  }
}

export async function startVoiceSession(input: {
  user_id?: string
  topic_id?: string
}): Promise<StartSessionResult> {
  const response = await fetch("/api/voice/sessions", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      user_id: input.user_id ?? "default",
      topic_id: input.topic_id ?? "travel",
    }),
  })
  if (!response.ok) {
    throw new Error(await parseError(response))
  }
  const data = (await response.json()) as any
  return {
    session_id: String(data?.session_id ?? ""),
    briefing: toBriefing(data),
  }
}

export async function endVoiceSession(sessionId: string): Promise<{ ended: boolean }> {
  const response = await fetch(`/api/voice/sessions/${encodeURIComponent(sessionId)}/end`, {
    method: "POST",
  })
  if (!response.ok) {
    throw new Error(await parseError(response))
  }
  return response.json().catch(() => ({ session_id: sessionId, ended: true }))
}

export async function fetchScorecard(sessionId: string): Promise<Scorecard> {
  const response = await fetch(`/api/xray/${encodeURIComponent(sessionId)}`)
  if (!response.ok) {
    throw new Error(await parseError(response))
  }
  const data = (await response.json()) as any
  if (data && !data.session_id) {
    data.session_id = sessionId
  }
  return data as Scorecard
}
