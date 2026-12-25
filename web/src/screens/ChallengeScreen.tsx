import { useEffect, useRef, useState } from 'react'
import type { AnswerFeedback, AudioFailureReason, Language, Question } from './types'

interface ChallengeScreenProps {
  language: Language
  challengeId: string | null
  question: Question
  questionIndex: number
  questionCount: number
  answerLocked: boolean
  answerFeedback: AnswerFeedback | null
  statusMessage: string
  // it's a callback prop and a function
  onStartAudioTimer: (
    challengeId: string, questionId: string
  ) => Promise<void>
  onTimerActivated: (questionId: string) => void
  onAudioUnavailable: (questionId: string, reason: AudioFailureReason) => Promise<void>
  onSubmitAnswer: (selectedIndex: number) => void
}

export function ChallengeScreen({
  language,
  challengeId,
  question,
  answerLocked,
  answerFeedback,
  statusMessage,
  onStartAudioTimer,
  onTimerActivated,
  onAudioUnavailable,
  onSubmitAnswer,
}: ChallengeScreenProps) {
  const isAudio = question.media?.type === 'audio'
  const limitSeconds = isAudio ? 12 : 10
  const [timerActive, setTimerActive] = useState(!isAudio)
  const [remainingSeconds, setRemainingSeconds] = useState(limitSeconds)
  const [audioError, setAudioError] = useState('')
  const failureReported = useRef(false)
  const failureReason = useRef<AudioFailureReason>('load_error')
  // Prevent duplicate timer-start API requests for the same audio question.
  const timerStartRequested = useRef(false)
  const onTimerActivatedRef = useRef(onTimerActivated)
  const onAudioUnavailableRef = useRef(onAudioUnavailable)

  useEffect(() => {
    onTimerActivatedRef.current = onTimerActivated
  }, [onTimerActivated])

  useEffect(() => {
    onAudioUnavailableRef.current = onAudioUnavailable
  }, [onAudioUnavailable])

  useEffect(() => {
    timerStartRequested.current = false
    failureReported.current = false
    setAudioError('')
    setRemainingSeconds(limitSeconds)
    setTimerActive(!isAudio)
    if (!isAudio) onTimerActivatedRef.current(question.id)
  }, [question.id, isAudio, limitSeconds])

  const reportAudioFailure = (reason: AudioFailureReason) => {
    if (failureReported.current) return
    failureReported.current = true
    failureReason.current = reason
    setTimerActive(false)
    setAudioError(language === 'de'
      ? 'Audio nicht verfügbar. Zurück zum Start…'
      : 'Audio unavailable. Returning to Start…')
  }

  useEffect(() => {
    if (isAudio && !question.media?.src) reportAudioFailure('missing_source')
  }, [isAudio, question.id, question.media?.src])

  useEffect(() => {
    if (!audioError) return
    const timeout = window.setTimeout(() => {
      void onAudioUnavailableRef.current(question.id, failureReason.current)
    }, 2_000)
    return () => window.clearTimeout(timeout)
  }, [audioError, question.id])

  useEffect(() => {
    if (answerLocked) setTimerActive(false)
  }, [answerLocked])

  useEffect(() => {
    if (!isAudio || timerActive || answerLocked || audioError) return

    const timeout = window.setTimeout(() => {
      reportAudioFailure('playback_timeout')
    }, 5_000)

    return () => window.clearTimeout(timeout)
  }, [isAudio, timerActive, answerLocked, question.id, audioError])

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
    if (!isAudio || !challengeId || timerStartRequested.current || answerLocked || audioError) return
    timerStartRequested.current = true

    void onStartAudioTimer(challengeId, question.id)
      .then(() => {
        setRemainingSeconds(limitSeconds)
        setTimerActive(true)
        onTimerActivatedRef.current(question.id)
      })
      .catch(() => {
        timerStartRequested.current = false
        reportAudioFailure('timer_start_failed')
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
      {isAudio && question.media?.src && <audio
        autoPlay
        src={`/${question.media.src}`}
        onPlaying={handleAudioPlaying}
        onError={() => reportAudioFailure('load_error')}
      />}
      <div className="answer-grid">
        {question.answers.map((answer, index) => (
          <button
            key={answer}
            className={answerFeedback?.correctIndex === index
              ? 'answer-correct'
              : answerFeedback?.selectedIndex === index
                ? 'answer-wrong'
                : ''}
            disabled={answerLocked || !!audioError || (isAudio && !timerActive)}
            onClick={() => onSubmitAnswer(index)}
          >{answer}</button>
        ))}
      </div>
      {(audioError || statusMessage) && <p className="status">{audioError || statusMessage}</p>}
    </section>
  )
}
