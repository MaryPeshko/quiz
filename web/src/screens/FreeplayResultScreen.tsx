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
        <button type="button" onClick={onNewQuestion}>
          <span>B1</span>{isGerman ? 'Neue Frage' : 'New question'}
        </button>
        <button type="button" onClick={onBackToStart}>
          <span>B2</span>{isGerman ? 'Zurück zum Start' : 'Back to start'}
        </button>
      </div>
      <p className="freeplay-return-hint">
        {isGerman ? 'Automatische Rückkehr in 15 Sekunden' : 'Returning to start in 15 seconds'}
      </p>
    </section>
  )
}