import type { FreeplayResult, Language, Question } from './types'

interface FreeplayResultScreenProps {
  language: Language
  question: Question
  result: FreeplayResult
  onNewQuestion: () => void
  onBackToStart: () => void
}

export function FreeplayResultScreen({
  language,
  question,
  result,
  onNewQuestion,
  onBackToStart,
}: FreeplayResultScreenProps) {
  const isGerman = language === 'de'

  return (
    <section className="screen freeplay-result-screen">
      <p className="freeplay-result-status">
        {result.answered
          ? result.is_correct
            ? (isGerman ? 'Richtig!' : 'Correct!')
            : (isGerman ? 'Falsch' : 'Wrong')
          : (isGerman ? 'Keine Antwort' : 'No answer')}
      </p>
      <h2>{question.prompt}</h2>
      {question.image && <img className="answer-image" src={`/${question.image}`} alt="Bird" />}
      <p className="freeplay-correct-answer">
        {isGerman ? 'Richtige Antwort:' : 'Correct answer:'} <strong>{result.correct_answer}</strong>
      </p>
      <div className="freeplay-result-actions">
        <button type="button" className="freeplay-result-button b1-button" onClick={onNewQuestion}>
          {isGerman ? 'Neue Frage' : 'New question'}
        </button>
        <button type="button" className="freeplay-result-button b2-button" onClick={onBackToStart}>
          {isGerman ? 'Zurück zum Start' : 'Back to start'}
        </button>
        <div className="freeplay-button-placeholder b3-placeholder" aria-hidden="true" />
        <div className="freeplay-button-placeholder b4-placeholder" aria-hidden="true" />
      </div>
      <p className="freeplay-return-hint">
        {isGerman ? 'Automatische Rückkehr in 15 Sekunden' : 'Returning to start in 15 seconds'}
      </p>
    </section>
  )
}