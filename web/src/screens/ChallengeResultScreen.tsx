import { useEffect, useState } from 'react'
import type { Language } from './types'

export type ChallengeAnswerOutcome = 'correct' | 'wrong' | 'no-answer'

interface ChallengeResultScreenProps {
  language: Language
  outcome: ChallengeAnswerOutcome
  hasNextQuestion: boolean
}

export function ChallengeResultScreen({
  language,
  outcome,
  hasNextQuestion,
}: ChallengeResultScreenProps) {
  const [birdFrame, setBirdFrame] = useState(0)
  const isGerman = language === 'de'
  const isCorrect = outcome === 'correct'
  const birdFrames = isCorrect
    ? ['/assets/result/C-ChiffChaff-8x.png', '/assets/result/C-ChiffChaff2-8x.png']
    : ['/assets/result/D-ChiffChaffSad-8x.png', '/assets/result/D-ChiffChaffSad2-8x.png']
  const title = isGerman
    ? outcome === 'correct' ? 'Richtig' : outcome === 'wrong' ? 'Falsch' : 'Keine Antwort'
    : outcome === 'correct' ? 'Correct' : outcome === 'wrong' ? 'Wrong' : 'No answer'

  useEffect(() => {
    const timer = window.setInterval(() => setBirdFrame((frame) => (frame + 1) % 2), 500)
    return () => window.clearInterval(timer)
  }, [])

  return (
    <section className="screen challenge-result-screen">
      <h1>{title}</h1>
      <div className="challenge-result-content">
        <img
          className="challenge-result-bird"
          src={birdFrames[birdFrame]}
          alt={isGerman ? 'Vogel' : 'Bird'}
        />
        <h2>
          {hasNextQuestion
            ? isGerman ? 'Die nächste Frage beginnt in 3 Sekunden' : 'The next question starts in 3 seconds'
            : isGerman ? 'Challenge abgeschlossen' : 'Challenge completed'}
        </h2>
      </div>
    </section>
  )
}