import type { Language } from './types'

interface AboutChallengeScreenProps {
  language: Language
  challengeEnabled: boolean | null
  statusMessage: string
  onBack: () => void
}

export function AboutChallengeScreen({
  language,
  challengeEnabled,
  statusMessage,
  onBack,
}: AboutChallengeScreenProps) {
  const german = language === 'de'

  return (
    <section className="screen about-challenge-screen">
      <div className="about-challenge-card">
        <p className="about-eyebrow">BIRDER LEADERBOARD</p>
        <h1>{german ? 'Challenge' : 'Challenge'}</h1>
        <p className="about-lead">
          {german
            ? 'Challenge is over. Now you can play for fun! Find a leaderboard at marynapeshko.github.io'
            : 'Challenge is over. Now you can play for fun! Find a leaderboard at marynapeshko.github.io'}
        </p>
        {statusMessage && <p className="about-status">{statusMessage}</p>}
        <div className="about-challenge-actions">
          <button type="button" className="about-back-button b1-button" onClick={onBack}>
            {german ? 'Zurück' : 'Back'}
          </button>
          <div className="about-button-placeholder b2-button-placeholder" aria-hidden="true" />
          <div className="about-button-placeholder b3-button-placeholder" aria-hidden="true" />
          <div className="about-button-placeholder b4-button-placeholder" aria-hidden="true" />
        </div>
      </div>
    </section>
  )
}