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
      <button className="back-button" onClick={onBackToStart}>
        B2 / B4 {language === 'de' ? 'Zum Start' : 'Back to start'}
      </button>
    </section>
  )
}
