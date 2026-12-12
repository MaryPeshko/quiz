import { ASSETS } from '../assets'
import type { Language } from './types'

interface StartScreenProps {
  language: Language
  heronFrame: number
  statusMessage: string
  onFreePlay: () => void
  onChallenge: () => void
  onToggleLanguage: () => void
  onOpenLeaderboard: () => void
}

export function StartScreen({
  language,
  heronFrame,
  statusMessage,
  onFreePlay,
  onChallenge,
  onToggleLanguage,
  onOpenLeaderboard,
}: StartScreenProps) {
  return (
    <section
      className="start-screen screen"
      style={{
        backgroundImage:
          `linear-gradient(rgba(8, 38, 54, 0.2),
           rgba(8, 38, 54, 0.45)), 
           url('${ASSETS.startScreen.background}')`,
      }}
    >
      <div className="start-hero">
        <h1>WHAT BIRD IS IT?</h1>
        <img
          className="heron"
          src={ASSETS.animation.heronFrames[heronFrame]}
          alt="Heron"
        />
      </div>
      <div className="start-actions">
        <button onClick={onFreePlay}>
          <span>B1</span>
          {language === 'de' ? 'Freies Spiel' : 'Free Play'}
        </button>
        <button onClick={onChallenge}>
          <span>B2</span>
          Challenge
        </button>
        <button onClick={onToggleLanguage}>
          <span>B3</span>
          DE / ENG
        </button>
        <button onClick={onOpenLeaderboard}>
          <span>B4</span>
          {language === 'de' ? 'Bestenliste' : 'Leaderboard'}
        </button>
      </div>
      {statusMessage && <p className="status">{statusMessage}</p>}
    </section>
  )
}
