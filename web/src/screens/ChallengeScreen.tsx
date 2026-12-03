import { ASSETS } from '../assets'
import type { Question } from './types'

interface ChallengeScreenProps {
  question: Question
  questionIndex: number
  questionCount: number
  answerIndex: number
  statusMessage: string
  onSubmitAnswer: (selectedIndex: number) => void
}

export function ChallengeScreen({
  question,
  questionIndex,
  questionCount,
  answerIndex,
  statusMessage,
  onSubmitAnswer,
}: ChallengeScreenProps) {
  return (
    <section className="screen challenge-screen">
      <div className="question-progress">{questionIndex + 1} / {questionCount}</div>
      <h1>{question.prompt}</h1>
      {question.image && <img className="answer-image" src={`/${question.image}`} alt="Bird" />}
      {question.media && <audio autoPlay controls src={question.media.src ? `/${question.media.src}` : ASSETS.audio.attract} />}
      <div className="answer-grid">
        {question.answers.map((answer, index) => (
          <button
            key={answer}
            className={answerIndex === index ? 'selected' : ''}
            onClick={() => onSubmitAnswer(index)}
          ><span>B{index + 1}</span>{answer}</button>
        ))}
      </div>
      {statusMessage && <p className="status">{statusMessage}</p>}
    </section>
  )
}
