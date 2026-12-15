import { useEffect, useRef, useState } from 'react'
import { ASSETS } from '../assets'
import type { Language, Question } from './types'

interface FreeplayScreenProps {
  language: Language
  question: Question
  questionKey: number
  answerIndex: number
  statusMessage: string
  onStartAudioTimer: (questionId: string) => Promise<void>
  onSubmitAnswer: (selectedIndex: number) => void
  onTimeUp: () => void
}

export function FreeplayScreen({
  language,
  question,
  questionKey,
  answerIndex,
  statusMessage,
  onStartAudioTimer,
  onSubmitAnswer,
  onTimeUp,
}: FreeplayScreenProps) {
  const isAudio = question.media?.type === 'audio'
  const limitMs = isAudio ? 12_000 : 10_000
  const [timerActive, setTimerActive] = useState(!isAudio)
  const [remainingMs, setRemainingMs] = useState(limitMs)
  const [audioError, setAudioError] = useState('')
  const audioRef = useRef<HTMLAudioElement>(null)
  const timerStartRequested = useRef(false)
  const timeoutSubmitted = useRef(false)
  const onTimeUpRef = useRef(onTimeUp)

  useEffect(() => {
    onTimeUpRef.current = onTimeUp
  }, [onTimeUp])

  useEffect(() => {
    timerStartRequested.current = false
    timeoutSubmitted.current = false
    setAudioError('')
    setRemainingMs(limitMs)
    setTimerActive(!isAudio)
  }, [questionKey, isAudio, limitMs])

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
    if (!isAudio || timerStartRequested.current) return
    timerStartRequested.current = true
    setAudioError('')
    void onStartAudioTimer(question.id)
      .then(() => setTimerActive(true))
      .catch(() => {
        timerStartRequested.current = false
        setAudioError('Audio timer could not start')
      })
  }

  const replayAudio = () => {
    const audio = audioRef.current
    if (!audio) return
    audio.currentTime = 0
    void audio.play().catch(() => setAudioError('Audio playback failed'))
  }

  return (
    <section className="screen challenge-screen freeplay-screen">
      <div className="question-timer" aria-live="polite">
        {isAudio && !timerActive
          ? (language === 'de' ? 'Audio startet…' : 'Starting audio…')
          : `${(remainingMs / 1000).toFixed(1)} s`}
      </div>
      <h2>{question.prompt}</h2>
      {question.image && <img className="answer-image" src={`/${question.image}`} alt="Bird" />}
      {question.media && (
        <>
          <audio
            ref={audioRef}
            autoPlay
            src={question.media.src ? `/${question.media.src}` : ASSETS.audio.attract}
            onPlaying={handleAudioPlaying}
          />
          <button type="button" className="freeplay-replay" onClick={replayAudio}>
            {language === 'de' ? 'Ton wiederholen' : 'Replay sound'}
          </button>
        </>
      )}
      <div className="answer-grid">
        {question.answers.map((answer, index) => (
          <button
            key={`${question.id}-${index}`}
            className={answerIndex === index ? 'selected' : ''}
            onClick={() => onSubmitAnswer(index)}
          ><span>B{index + 1}</span>{answer}</button>
        ))}
      </div>
      {(statusMessage || audioError) && <p className="status">{statusMessage || audioError}</p>}
    </section>
  )
}