import type { ReactNode } from "react"

type BriefingInput = {
  topic?: string
  topic_id?: string
  topicId?: string
  target_phrases?: string[] | readonly string[]
  targetPhrases?: string[] | readonly string[]
  phrases?: string[] | readonly string[]
  habit_focus?: string | null
  habitFocus?: string | null
  habit?: string | null
}

export type MissionBriefingProps = {
  briefing?: BriefingInput | null
  missionBriefing?: BriefingInput | null
  data?: BriefingInput | null
  result?: BriefingInput | null
  topic?: string
  title?: string
  phrases?: string[] | readonly string[]
  targetPhrases?: string[] | readonly string[]
  target_phrases?: string[] | readonly string[]
  habitFocus?: string | null
  habit_focus?: string | null
  children?: ReactNode
  className?: string
}

function normalize(input: MissionBriefingProps): {
  topic: string
  phrases: string[]
  habitFocus: string | null
} {
  const source =
    input.briefing ?? input.missionBriefing ?? input.data ?? input.result ?? input
  const topic =
    (source as any)?.topic ??
    (source as any)?.topic_id ??
    (source as any)?.topicId ??
    input.topic ??
    input.title ??
    "Practice"
  const phrasesRaw =
    (source as any)?.target_phrases ??
    (source as any)?.targetPhrases ??
    (source as any)?.phrases ??
    input.phrases ??
    input.targetPhrases ??
    input.target_phrases ??
    []
  const phrases = Array.isArray(phrasesRaw) ? phrasesRaw.map(String) : []
  const habitFocus =
    (source as any)?.habit_focus ??
    (source as any)?.habitFocus ??
    (source as any)?.habit ??
    input.habit_focus ??
    input.habitFocus ??
    null
  return { topic: String(topic), phrases, habitFocus }
}

export function MissionBriefing(props: MissionBriefingProps) {
  const { topic, phrases, habitFocus } = normalize(props)
  return (
    <section className={props.className} aria-label="Mission Briefing" data-testid="mission-briefing" data-section="mission_briefing">
      <header>
        <h2>Mission Briefing</h2>
        {topic ? <p className="mission-topic">{topic}</p> : null}
      </header>
      <ul className="target-phrases">
        {phrases.map((phrase, index) => (
          <li key={index} className="target-phrase">
            {phrase}
          </li>
        ))}
      </ul>
      {habitFocus ? (
        <p className="habit-focus">Habit focus: {habitFocus}</p>
      ) : null}
      {props.children}
    </section>
  )
}

export default MissionBriefing
