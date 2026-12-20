import { useEffect, useRef, useState } from 'react'
import { ASSETS } from '../assets'
import type { Question } from './types'

interface ChallengeScreenProps {
  challengeId: string | null
  question: Question
  questionIndex: number
  questionCount: number
  answerIndex: number
  answerLocked: boolean
  statusMessage: string
  // it's a callback prop and a function
  onStartAudioTimer: (
    challengeId: string, questionId: string
  ) => Promise<void>
  onTimerActivated: (questionId: string) => void
  onSubmitAnswer: (selectedIndex: number) => void
}

export function ChallengeScreen({
  challengeId,
  question,
  answerIndex,
  answerLocked,
  statusMessage,
  onStartAudioTimer,
  onTimerActivated,
  onSubmitAnswer,
}: ChallengeScreenProps) {
  const isAudio = question.media?.type === 'audio'
  const limitSeconds = isAudio ? 12 : 10
  const [timerActive, setTimerActive] = useState(!isAudio)
  const [remainingSeconds, setRemainingSeconds] = useState(limitSeconds)
  // Prevent duplicate timer-start API requests for the same audio question.
  const timerStartRequested = useRef(false)

  useEffect(() => {
    timerStartRequested.current = false
    setRemainingSeconds(limitSeconds)
    setTimerActive(!isAudio)
    if (!isAudio) onTimerActivated(question.id)
  }, [question.id, isAudio, limitSeconds])

  useEffect(() => {
    if (answerLocked) setTimerActive(false)
  }, [answerLocked])

  useEffect(() => {
    if (!timerActive) return

    const startedAt = performance.now()
    const interval = window.setInterval(() => {
      const elapsedSeconds = (performance.now() - startedAt) / 1000
      setRemainingSeconds(Math.max(0, limitSeconds - elapsedSeconds))
    }, 100)

    return () => window.clearInterval(interval)
  }, [timerActive, limitSeconds, question.id])

  const handleAudioPlaying = () => {
    if (!isAudio || !challengeId || timerStartRequested.current || answerLocked) return
    timerStartRequested.current = true

    void onStartAudioTimer(challengeId, question.id)
      .then(() => {
        setRemainingSeconds(limitSeconds)
        setTimerActive(true)
        onTimerActivated(question.id)
      })
      .catch(() => {
        timerStartRequested.current = false
      })
  }

  return (
    <section className="screen challenge-screen">
      <div className="question-timer" aria-live="polite">
        {isAudio && !timerActive && !answerLocked
          ? 'Starting audio…'
          : `${remainingSeconds.toFixed(1)} s`}
      </div>
      <h2>{question.prompt}</h2>
      {question.image && <img className="answer-image" src={`/${question.image}`} alt="Bird" />}
      {question.media && <audio
        autoPlay
        src={question.media.src ? `/${question.media.src}` : ASSETS.audio.attract}
        onPlaying={handleAudioPlaying}
      />}
      <div className="answer-grid">
        {question.answers.map((answer, index) => (
          <button
            key={answer}
            className={answerIndex === index ? 'selected' : ''}
            disabled={answerLocked}
            onClick={() => onSubmitAnswer(index)}
          ><span>B{index + 1}</span>{answer}</button>
        ))}
      </div>
      {statusMessage && <p className="status">{statusMessage}</p>}
    </section>
  )
}
