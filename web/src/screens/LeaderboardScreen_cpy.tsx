import type { Language, LeaderboardRecord } from './types'

interface LeaderboardScreenProps {
  language: Language
  records: LeaderboardRecord[]
  onBackToStart: () => void
}

export function LeaderboardScreen({ language, records, onBackToStart }: LeaderboardScreenProps) {
  return (
    <section className="screen leaderboard-screen">
      <h1>{language === 'de' ? 'Lokale Bestenliste' : 'Local Leaderboard'}</h1>
      <ol className="leaderboard-list">
        {records.map((record, index) => (
          <li key={`${record.nickname}-${record.timestamp_utc}`}>
            <span>{index + 1}</span>
            <strong>{record.nickname}</strong>
            <b>{record.score}</b>
          </li>
        ))}
      </ol>
      <div className="leaderboard-actions">
        <button type="button" className="leaderboard-back-button b1-button" onClick={onBackToStart}>
          {language === 'de' ? 'Zum Start' : 'Back to start'}
        </button>
        <div className="leaderboard-button-placeholder b2-button-placeholder" aria-hidden="true" />
        <div className="leaderboard-button-placeholder b3-button-placeholder" aria-hidden="true" />
        <div className="leaderboard-button-placeholder b4-button-placeholder" aria-hidden="true" />
      </div>
    </section>
  )
}
