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
            ? 'Teste dein Vogelwissen, trage dich in die Bestenliste ein und und gewinne Preise!'
            : 'Test your bird knowledge, earn a place on the leaderboard and win prizes!'}
        </p>
        <p className="about-lead">{challengeEnabled === null
          ? (german
            ? 'Der Turnierstatus kann gerade nicht geprüft werden. Bitte versuche es später erneut.'
            : 'Tournament availability cannot be checked right now. Please try again later.')
          : (german
            ? 'Das Turnier ist derzeit nicht aktiv. Komm zurück, wenn die Challenge geöffnet ist.'
            : 'The tournament is not active right now. Come back when the Challenge is open.')}</p>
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