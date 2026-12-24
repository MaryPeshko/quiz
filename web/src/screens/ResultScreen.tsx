import type { Language, Result } from './types'

interface ResultScreenProps {
  language: Language
  result: Result
  onBackToStart: () => void
}

export function ResultScreen({ language, result, onBackToStart }: ResultScreenProps) {
  return (
    <section className="screen result-screen">
      <h1>{language === 'de' ? 'Ergebnis' : 'Result'}</h1>
      <div className="final-score">{result.total_score}</div>
      <p>{language === 'de' ? `Du bist auf Platz ${result.placement}` : `You're on ${result.placement} place`}</p>
      <ol className="podium leaderboard-list">
        {result.top_10.map((record, index) => (
          <li key={`${record.nickname}-${record.timestamp_utc}`}>
            <span>{index + 1}</span>
            <strong>{record.nickname}</strong>
            <b>{record.score}</b>
          </li>
        ))}
      </ol>
      <div className="result-actions">
        <button type="button" className="result-back-button b1-button" onClick={onBackToStart}>
          {language === 'de' ? 'Zum Start' : 'Back to start'}
        </button>
        <div className="result-button-placeholder b2-button-placeholder" aria-hidden="true" />
        <div className="result-button-placeholder b3-button-placeholder" aria-hidden="true" />
        <div className="result-button-placeholder b4-button-placeholder" aria-hidden="true" />
      </div>
    </section>
  )
}
