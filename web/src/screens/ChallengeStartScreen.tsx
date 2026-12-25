import { useEffect } from 'react'
import { ASSETS } from '../assets'
import type { Language } from './types'

interface ChallengeStartScreenProps {
  language: Language
  onStart: () => void
  onStartScreen: () => void
}

export function ChallengeStartScreen({ language, onStart, onStartScreen }: ChallengeStartScreenProps) {
  useEffect(() => {
    const audio = new Audio(ASSETS.audio.challengeHeadphonesTrack)
    let repeatsRemaining = 1

    const handleEnded = () => {
      if (repeatsRemaining === 0) return
      repeatsRemaining -= 1
      audio.currentTime = 0
      void audio.play().catch(() => undefined)
    }

    audio.volume = 0.25
    audio.addEventListener('ended', handleEnded)
    void audio.play().catch(() => undefined)

    return () => {
      audio.removeEventListener('ended', handleEnded)
      audio.pause()
      audio.currentTime = 0
    }
  }, [])

  return (
    <section
      className="screen freeplay-start-screen"
      style={{
        backgroundImage:
          `linear-gradient(rgba(8, 38, 54, 0.2), rgba(8, 38, 54, 0.45)),
           url('${ASSETS.startScreen.background}')`,
      }}
    >
      <p className="challenge-start-description">
        {language === 'de'
          ? 'Du beantwortest 12 Fragen. 4 davon sind Audio-Fragen (prüfe, ob die Kopfhörer funktionieren, du solltest einen Song hören).'
          : 'You will answer 12 questions. 4 of them are audio questions (check if the headphones work, you should hear a song).'}
      </p>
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
