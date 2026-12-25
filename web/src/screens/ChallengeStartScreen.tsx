import { ASSETS } from '../assets'
import type { Language } from './types'

interface ChallengeStartScreenProps {
  language: Language
  onStart: () => void
  onStartScreen: () => void
}

export function ChallengeStartScreen({ language, onStart, onStartScreen }: ChallengeStartScreenProps) {
  return (
    <section
      className="screen freeplay-start-screen"
      style={{
        backgroundImage:
          `linear-gradient(rgba(8, 38, 54, 0.2), rgba(8, 38, 54, 0.45)),
           url('${ASSETS.startScreen.background}')`,
      }}
    >
      <h1 className="challenge-start-title">
        {language === 'de'
          ? 'Bist du bereit herauszufinden, wie gut du dich mit Vögeln auskennst?'
          : 'Are you ready to find out how well you know birds?'}
      </h1>
      <div className="freeplay-start-actions">
        <button type="button" className="freeplay-start-button" onClick={onStart}>
          {language === 'de' ? 'Spielen' : 'Play'}
        </button>
        <button type="button" className="freeplay-start-screen-button" onClick={onStartScreen}>
          {language === 'de' ? 'Zurück' : 'Back'}
        </button>
        <div className="freeplay-button-placeholder b3-placeholder" aria-hidden="true" />
        <div className="freeplay-button-placeholder b4-placeholder" aria-hidden="true" />
      </div>
    </section>
  )
}
