type ScorecardInput = any

export type XRayScorecardProps = {
  scorecard?: ScorecardInput
  data?: ScorecardInput
  result?: ScorecardInput
  xray?: ScorecardInput
  className?: string
  children?: any
}

function normalize(input: XRayScorecardProps) {
  const source =
    input.scorecard ?? input.data ?? input.result ?? input.xray ?? input
  const upgrades =
    source?.sentence_upgrades ?? source?.sentenceUpgrades ?? source?.upgrades ?? []
  const habits =
    source?.grammar_habits ?? source?.grammarHabits ?? source?.habits ?? []
  const redflags =
    source?.pronunciation_redflags ??
    source?.pronunciationRedflags ??
    source?.redflags ??
    source?.pronunciation ??
    []
  const fluency = source?.fluency ?? source?.fluencyMetrics ?? null
  const hitRate =
    source?.target_phrase_hit_rate ??
    source?.targetPhraseHitRate ??
    source?.hit_rate ??
    source?.hitRate ??
    0
  const sessionId = source?.session_id ?? source?.sessionId ?? ""
  return { upgrades, habits, redflags, fluency, hitRate, sessionId, source }
}

export function XRayScorecard(props: XRayScorecardProps) {
  const { upgrades, habits, redflags, fluency, hitRate, sessionId } = normalize(props)
  return (
    <section className={props.className} aria-label="X-Ray Scorecard">
      <header>
        <h2>X-Ray Scorecard</h2>
        {sessionId ? <p className="session-id">{sessionId}</p> : null}
      </header>

      <div className="scorecard-section sentence-upgrades" data-section="sentence_upgrades" data-testid="sentence-upgrades">
        <h3>Sentence upgrades</h3>
        {Array.isArray(upgrades) && upgrades.length > 0 ? (
          <ul>
            {upgrades.map((u: any, i: number) => (
              <li key={i} className="sentence-upgrade">
                <span className="original">{u?.original ?? u?.before ?? ""}</span>
                {" -> "}
                <span className="upgraded">{u?.upgraded ?? u?.after ?? ""}</span>
              </li>
            ))}
          </ul>
        ) : (
          <p className="empty">No sentence upgrades.</p>
        )}
      </div>

      <div className="scorecard-section grammar-habits" data-section="grammar_habits" data-testid="grammar-habits">
        <h3>Grammar habits</h3>
        {Array.isArray(habits) && habits.length > 0 ? (
          <ul>
            {habits.map((h: any, i: number) => (
              <li key={i} className="grammar-habit">
                <span className="pattern">{h?.pattern ?? ""}</span>
                {typeof h?.count === "number" ? (
                  <span className="count"> ({h.count})</span>
                ) : null}
                {h?.example ? <span className="example"> — {h.example}</span> : null}
              </li>
            ))}
          </ul>
        ) : (
          <p className="empty">No grammar habits.</p>
        )}
      </div>

      <div className="scorecard-section pronunciation-redflags" data-section="pronunciation_redflags" data-testid="pronunciation-redflags">
        <h3>Pronunciation red flags</h3>
        {Array.isArray(redflags) && redflags.length > 0 ? (
          <ul>
            {redflags.map((r: any, i: number) => (
              <li key={i} className="pronunciation-redflag">
                <span className="word">{r?.word ?? ""}</span>
                {r?.user_ipa || r?.userIpa ? (
                  <span className="user-ipa"> ({r?.user_ipa ?? r?.userIpa})</span>
                ) : null}
                {r?.target_ipa || r?.targetIpa ? (
                  <span className="target-ipa"> → {r?.target_ipa ?? r?.targetIpa}</span>
                ) : null}
              </li>
            ))}
          </ul>
        ) : (
          <p className="empty">No pronunciation red flags.</p>
        )}
      </div>

      <div className="scorecard-section fluency" data-section="fluency" data-testid="fluency">
        <h3>Fluency</h3>
        {fluency ? (
          <p>
            {typeof fluency?.wpm === "number" ? `${fluency.wpm.toFixed(1)} WPM` : ""}
            {typeof fluency?.hesitations === "number"
              ? ` · ${fluency.hesitations} hesitations`
              : ""}
            {typeof fluency?.speaking_seconds === "number" ||
            typeof fluency?.speakingSeconds === "number"
              ? ` · ${Number(fluency?.speaking_seconds ?? fluency?.speakingSeconds).toFixed(1)}s`
              : ""}
          </p>
        ) : (
          <p className="empty">Fluency not measured in v1.</p>
        )}
      </div>

      <div className="scorecard-section target-phrase-hit-rate" data-section="target_phrase_hit_rate" data-testid="target-phrase-hit-rate">
        <h3>Target phrase hit rate</h3>
        <p>{Math.round(Number(hitRate || 0) * 100)}%</p>
      </div>

      {props.children}
    </section>
  )
}

export default XRayScorecard
