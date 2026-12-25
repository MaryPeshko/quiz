import { useEffect, useRef, useState } from 'react'
import type { AnswerFeedback, AudioFailureReason, Language, Question } from './types'

interface FreeplayScreenProps {
  language: Language
  question: Question
  questionKey: number
  answerLocked: boolean
  answerFeedback: AnswerFeedback | null
  statusMessage: string
  onStartAudioTimer: (questionId: string) => Promise<void>
  onTimerActivated: (questionId: string) => void
  onAudioUnavailable: (questionId: string, reason: AudioFailureReason) => Promise<void>
  onSubmitAnswer: (selectedIndex: number) => void
  onTimeUp: () => void
}

export function FreeplayScreen({
  language,
  question,
  questionKey,
  answerLocked,
  answerFeedback,
  statusMessage,
  onStartAudioTimer,
  onTimerActivated,
  onAudioUnavailable,
  onSubmitAnswer,
  onTimeUp,
}: FreeplayScreenProps) {
  const isAudio = question.media?.type === 'audio'
  const limitMs = isAudio ? 12_000 : 10_000
  const [timerActive, setTimerActive] = useState(!isAudio)
  const [remainingMs, setRemainingMs] = useState(limitMs)
  const [audioError, setAudioError] = useState('')
  const failureReported = useRef(false)
  const failureReason = useRef<AudioFailureReason>('load_error')
  const audioRef = useRef<HTMLAudioElement>(null)
  const timerStartRequested = useRef(false)
  const timeoutSubmitted = useRef(false)
  const onTimeUpRef = useRef(onTimeUp)
  const onAudioUnavailableRef = useRef(onAudioUnavailable)

  useEffect(() => {
    onTimeUpRef.current = onTimeUp
  }, [onTimeUp])

  useEffect(() => {
    onAudioUnavailableRef.current = onAudioUnavailable
  }, [onAudioUnavailable])

  useEffect(() => {
    timerStartRequested.current = false
    timeoutSubmitted.current = false
    failureReported.current = false
    setAudioError('')
    setRemainingMs(limitMs)
    setTimerActive(!isAudio)
  }, [questionKey, isAudio, limitMs])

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
  }, [isAudio, timerActive, answerLocked, questionKey, audioError])

  useEffect(() => {
    if (!timerActive) return

    const startedAt = performance.now()
    const interval = window.setInterval(() => {
      const elapsedMs = performance.now() - startedAt
      setRemainingMs(Math.max(0, limitMs - elapsedMs))
    }, 100)
    const timeout = window.setTimeout(() => {
      if (timeoutSubmitted.current) return
      timeoutSubmitted.current = true
      onTimeUpRef.current()
    }, limitMs)

    return () => {
      window.clearInterval(interval)
      window.clearTimeout(timeout)
    }
  }, [timerActive, limitMs, questionKey])

  const handleAudioPlaying = () => {
    if (!isAudio || timerStartRequested.current || answerLocked || audioError) return
    timerStartRequested.current = true
    setAudioError('')
    void onStartAudioTimer(question.id)
      .then(() => {
        setTimerActive(true)
        onTimerActivated(question.id)
      })
      .catch(() => {
        timerStartRequested.current = false
        reportAudioFailure('timer_start_failed')
      })
  }

  return (
    <section className="screen challenge-screen freeplay-screen">
      <div className="question-timer" aria-live="polite">
        {isAudio && !timerActive && !answerLocked
          ? (language === 'de' ? 'Audio startet…' : 'Starting audio…')
          : `${(remainingMs / 1000).toFixed(1)} s`}
      </div>
      <h2>{question.prompt}</h2>
      {question.image && <img className="answer-image" src={`/${question.image}`} alt="Bird" />}
      {isAudio && question.media?.src && (
        <>
          <audio
            ref={audioRef}
            autoPlay
            src={`/${question.media.src}`}
            onPlaying={handleAudioPlaying}
            onError={() => reportAudioFailure('load_error')}
          />
        </>
      )}
      <div className="answer-grid">
        {question.answers.map((answer, index) => (
          <button
            key={`${question.id}-${index}`}
            className={answerFeedback?.correctIndex === index
              ? 'answer-correct'
              : answerFeedback?.selectedIndex === index
                ? 'answer-wrong'
                : ''}
            onClick={() => onSubmitAnswer(index)}
            disabled={answerLocked || !!audioError || (isAudio && !timerActive)}
          >{answer}</button>
        ))}
      </div>
      {(statusMessage || audioError) && <p className="status">{statusMessage || audioError}</p>}
    </section>
  )
}