import { useState } from "react"
import { Button } from "@/components/ui/button"
import { useVoiceSession } from "./useVoiceSession"
import { MissionBriefing } from "./MissionBriefing"
import { XRayScorecard } from "./XRayScorecard"

export function VoicePage(props: { userId?: string; topicId?: string } = {}) {
  const [userId, setUserId] = useState(props?.userId ?? "default")
  const [topicId, setTopicId] = useState(props?.topicId ?? "travel")
  const session = useVoiceSession()
  const {
    briefing,
    status,
    error,
    interim,
    turns,
    followUp,
    listening,
    scorecard,
    audioUrl,
    supported,
  } = session

  return (
    <div className="mx-auto flex min-h-screen w-full max-w-6xl flex-col gap-4 px-4 py-4 sm:gap-6 sm:px-6 sm:py-6 md:px-8 md:py-8">
      <header className="space-y-1">
        <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">
          English Learning
        </p>
        <h1 className="text-xl font-semibold tracking-tight text-foreground sm:text-2xl">
          Voice Practice
        </h1>
      </header>

      {status !== "ready" && status !== "ended" && status !== "ending" ? (
        <form
          className="flex w-full min-w-0 flex-col gap-2 sm:flex-row sm:items-center"
          onSubmit={(e) => {
            e.preventDefault()
            void session.start(userId, topicId)
          }}
        >
          <label className="sr-only" htmlFor="voice-user">
            User id
          </label>
          <input
            id="voice-user"
            value={userId}
            onChange={(e) => setUserId(e.target.value)}
            placeholder="user id"
            className="h-9 w-full min-w-0 flex-1 rounded-md border border-input bg-background px-3 text-sm"
          />
          <label className="sr-only" htmlFor="voice-topic">
            Topic
          </label>
          <input
            id="voice-topic"
            value={topicId}
            onChange={(e) => setTopicId(e.target.value)}
            placeholder="topic"
            className="h-9 w-full min-w-0 flex-1 rounded-md border border-input bg-background px-3 text-sm"
          />
          <Button type="submit" disabled={status === "starting"}>
            {status === "starting" ? "Starting…" : "Start practice"}
          </Button>
        </form>
      ) : null}

      {error ? (
        <p className="text-sm text-destructive" role="alert">
          {error}
        </p>
      ) : null}

      {briefing ? <MissionBriefing briefing={briefing} /> : null}

      {status === "ready" ? (
        <div className="space-y-4">
          <div className="flex flex-wrap gap-2">
            <Button onClick={() => void session.toggleListening()} disabled={!supported}>
              {listening ? "Stop listening" : "Start listening"}
            </Button>
            <Button onClick={() => void session.end()}>
              End session
            </Button>
          </div>
          {!supported ? (
            <p className="text-sm text-muted-foreground">
              Speech recognition not supported in this browser.
            </p>
          ) : null}
          {interim ? (
            <p className="text-sm text-muted-foreground">Interim: {interim}</p>
          ) : null}
          {followUp ? (
            <p className="text-sm text-destructive" role="status" data-testid="follow-up">
              Follow-up: {followUp}
            </p>
          ) : null}

          <ul className="space-y-2">
            {turns.map((turn, index) => (
              <li key={index} className="rounded border p-2 text-sm">
                {turn.userText ? <p><strong>You:</strong> {turn.userText}</p> : null}
                {turn.reply ? <p><strong>Coach:</strong> {turn.reply}</p> : null}
                {turn.followUp ? (
                  <p className="text-destructive" data-testid="follow-up">
                    Follow-up: {turn.followUp}
                  </p>
                ) : null}
                {turn.audioBlob ? (
                  <button
                    type="button"
                    className="text-xs underline"
                    onClick={() => session.replayAudio(turn.audioBlob)}
                  >
                    Replay audio
                  </button>
                ) : null}
              </li>
            ))}
          </ul>

          {audioUrl ? (
            <audio id="voice-replay-audio" src={audioUrl} controls />
          ) : null}
        </div>
      ) : null}

      {status === "ending" ? <p>Ending session…</p> : null}

      {scorecard ? (
        <XRayScorecard scorecard={scorecard} />
      ) : null}
    </div>
  )
}

export { MissionBriefing } from "./MissionBriefing"
export { XRayScorecard } from "./XRayScorecard"
export { useVoiceSession } from "./useVoiceSession"
export { WebSocketTransport } from "./transport"
export * from "./api"
export default VoicePage
