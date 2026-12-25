import { useEffect, useRef, useState } from 'react'
import './styles/base.css'
import './styles/shared-controls.css'
import './styles/start.css'
import './styles/nickname-pin.css'
import './styles/challenge.css'
import './styles/challenge-result.css'
import './styles/freeplay.css'
import './styles/leaderboard.css'
import './styles/result.css'
import './styles/admin.css'
import './styles/about-challenge.css'
import './styles/heron.css'
import { ASSETS } from './assets'
import { useArcadeInput } from './hooks/useArcadeInput'
import type { LogicalInput } from './input/keyboardAdapter'
import { StartScreen } from './screens/StartScreen'
import { NicknameScreen } from './screens/NicknameScreen'
import { NicknameExitConfirmScreen } from './screens/NicknameExitConfirmScreen'
import { ChallengeScreen } from './screens/ChallengeScreen'
import { ChallengeResultScreen } from './screens/ChallengeResultScreen'
import type { ChallengeAnswerOutcome } from './screens/ChallengeResultScreen'
import { ChallengeStartScreen } from './screens/ChallengeStartScreen'
import { FreeplayStartScreen } from './screens/FreeplayStartScreen'
import { FreeplayScreen } from './screens/FreeplayScreen'
import { FreeplayResultScreen } from './screens/FreeplayResultScreen'
import { PinScreen } from './screens/PinScreen'
import { AdminScreen } from './screens/AdminScreen'
import { LeaderboardScreen } from './screens/LeaderboardScreen'
import { ResultScreen } from './screens/ResultScreen'
import { StopConfirmScreen } from './screens/StopConfirmScreen'
import { AboutChallengeScreen } from './screens/AboutChallengeScreen'
import type { AnswerFeedback, AudioFailureReason, FreeplayResult, Language, LeaderboardRecord, Question, Result, Screen } from './screens/types'

const API = '/api'
const LETTER_ROWS = ['qwertyuiop', 'asdfghjkl', 'zxcvbnm']

async function apiPost<T>(path: string, body: unknown): Promise<T> {
  const response = await fetch(`${API}${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  const data = await response.json()
  if (!response.ok) throw new Error(data?.error?.code || 'REQUEST_FAILED')
  return data as T
}

async function apiGet<T>(path: string): Promise<T> {
  const response = await fetch(`${API}${path}`)
  const data = await response.json()
  if (!response.ok) throw new Error(data?.error?.code || 'REQUEST_FAILED')
  return data as T
}

function App() {
  // 1) Component state (React-managed memory between renders)
  const [screen, setScreen] = useState<Screen>('start')
  const [language, setLanguage] = useState<Language>(() => {
    const saved = localStorage.getItem('birdquiz-language')
    return saved === 'de' ? 'de' : 'en'
  })
  const [nickname, setNickname] = useState('')
  const [letterRow, setLetterRow] = useState(1)
  const [letterColumn, setLetterColumn] = useState(0)
  const [nicknameError, setNicknameError] = useState('')
  const [nicknameValidating, setNicknameValidating] = useState(false)
  const [pin, setPin] = useState('')
  const [pinDigit, setPinDigit] = useState(0)
  const [adminIndex, setAdminIndex] = useState(0)
  const [challengeEnabled, setChallengeEnabled] = useState<boolean | null>(null)
  const [pinPurpose, setPinPurpose] = useState<'login' | 'availability'>('login')
  const [availabilityPinTarget, setAvailabilityPinTarget] = useState(false)
  const [challengeId, setChallengeId] = useState<string | null>(null)
  const [freeplayId, setFreeplayId] = useState<string | null>(null)
  const [freeplayQuestion, setFreeplayQuestion] = useState<Question | null>(null)
  const [freeplayQuestionKey, setFreeplayQuestionKey] = useState(0)
  const [freeplayResult, setFreeplayResult] = useState<FreeplayResult | null>(null)
  const [question, setQuestion] = useState<Question | null>(null)
  const [questionIndex, setQuestionIndex] = useState(0)
  const [questionCount, setQuestionCount] = useState(0)
  const [result, setResult] = useState<Result | null>(null)
  const [leaderboard, setLeaderboard] = useState<LeaderboardRecord[]>([])
  const [statusMessage, setStatusMessage] = useState('')
  const [heronFrame, setHeronFrame] = useState(0)
  const [answerLocked, setAnswerLocked] = useState(false)
  const [answerFeedback, setAnswerFeedback] = useState<AnswerFeedback | null>(null)
  const [challengeResult, setChallengeResult] = useState<{
    outcome: ChallengeAnswerOutcome
    hasNextQuestion: boolean
  } | null>(null)
  const [timerActivatedQuestionId, setTimerActivatedQuestionId] = useState<string | null>(null)
  const [pinReturnToStop, setPinReturnToStop] = useState(false)
  const freeplayStartInputReadyAt = useRef(0)
  const challengeStartInputReadyAt = useRef(0)
  const challengeInputReadyAt = useRef(0)
  const freeplayInputReadyAt = useRef(0)
  const nicknameValidationInProgress = useRef(false)

  useEffect(() => {
    void apiGet<{ challenge_enabled: boolean }>('/config')
      .then((config) => setChallengeEnabled(config.challenge_enabled))
      .catch(() => setChallengeEnabled(null))
  }, [])

  // 2) Small synchronization effect: persist language choice.
  useEffect(() => {
    localStorage.setItem('birdquiz-language', language)
  }, [language])

  // 3) Pure UI helpers and async actions (event handlers).
  const toggleLanguage = () => setLanguage((current) => (current === 'en' ? 'de' : 'en'))
  const enterFreeplayStart = () => {
    freeplayStartInputReadyAt.current = Date.now() + 500
    setScreen('freeplay-start')
  }
  const isFreeplayStartInputReady = () => Date.now() >= freeplayStartInputReadyAt.current
  const enterChallengeStart = () => {
    challengeStartInputReadyAt.current = Date.now() + 500
    setScreen('challenge-start')
  }
  const isChallengeStartInputReady = () => Date.now() >= challengeStartInputReadyAt.current
  const returnFromChallengeStart = () => {
    if (!isChallengeStartInputReady()) return
    setNickname('')
    setNicknameError('')
    setScreen('start')
  }

  const loadLeaderboard = async () => {
    const response = await fetch(`${API}/leaderboard/local`)
    const data = await response.json()
    setLeaderboard(data.records || [])
  }

  const openLeaderboard = async () => {
    await loadLeaderboard()
    setScreen('leaderboard')
  }

  const openChallenge = async () => {
    setStatusMessage('')
    try {
      const config = await apiGet<{ challenge_enabled: boolean }>('/config')
      setChallengeEnabled(config.challenge_enabled)
      if (config.challenge_enabled) {
        setScreen('nickname')
        setNickname('')
      } else {
        setScreen('about-challenge')
      }
    } catch (error) {
      setChallengeEnabled(null)
      setStatusMessage(error instanceof Error ? error.message : 'Challenge status unavailable')
      setScreen('about-challenge')
    }
  }

  const advanceFromChallengeResponse = async (nextQuestion: Question | null) => {
    if (nextQuestion) {
      challengeInputReadyAt.current = Date.now() + 500
      setAnswerFeedback(null)
      setQuestion(nextQuestion)
      setQuestionIndex((current) => current + 1)
      setStatusMessage('')
      setAnswerLocked(false)
      setChallengeResult(null)
      setScreen('challenge')
      return
    }
    await finishChallenge()
    setAnswerLocked(false)
  }

  const showChallengeResult = async (
    nextQuestion: Question | null,
    outcome: ChallengeAnswerOutcome,
  ) => {
    await new Promise((resolve) => window.setTimeout(resolve, 2_000))
    setChallengeResult({ outcome, hasNextQuestion: nextQuestion !== null })
    setScreen('challenge-result')
    await new Promise((resolve) => window.setTimeout(resolve, 3_000))
    await advanceFromChallengeResponse(nextQuestion)
  }

  const submitAnswer = async (selectedIndex: number) => {
    if (Date.now() < challengeInputReadyAt.current) return
    if (!challengeId || !question || answerLocked) return
    if (question.media?.type === 'audio' && timerActivatedQuestionId !== question.id) return
    setAnswerLocked(true)
    setStatusMessage('')
    try {
      const data = await apiPost<{
        accepted: boolean
        is_correct: boolean
        correct_index: number
        awarded_score: number
        next_question: Question | null
      }>('/challenges/answer', {
        challenge_id: challengeId,
        question_id: question.id,
        selected_index: selectedIndex,
      })
      setAnswerFeedback({ selectedIndex, correctIndex: data.correct_index })
      await showChallengeResult(
        data.next_question,
        selectedIndex === data.correct_index ? 'correct' : 'wrong',
      )
    } catch (error) {
      setAnswerLocked(false)
      setStatusMessage(error instanceof Error ? error.message : 'Answer failed')
    }
  }

  // It is an async event handler
  const submitNoAnswer = async () => {
    if (!challengeId || !question || answerLocked) return
    if (question.media?.type === 'audio' && timerActivatedQuestionId !== question.id) return
    setAnswerLocked(true)

    try {
      const data = await apiPost<{
        accepted: boolean
        correct_index: number
        awarded_score: number
        next_question: Question | null
      }>('/challenges/no-answer', {
        challenge_id: challengeId,
        question_id: question.id,
      })
      setAnswerFeedback({ selectedIndex: null, correctIndex: data.correct_index })
      await showChallengeResult(data.next_question, 'no-answer')
    } catch (error) {
      setAnswerLocked(false)
      setStatusMessage(error instanceof Error ? error.message : 'No-answer submit failed')
    }
  }

  const finishChallenge = async () => {
    if (!challengeId) return
    try {
      const data = await apiPost<Result>('/challenges/finish', { challenge_id: challengeId })
      setResult(data)
      setScreen('result')
    } catch (error) {
      setStatusMessage(error instanceof Error ? error.message : 'Finish failed')
    }
  }

  const startFreeplay = async () => {
    setStatusMessage('')
    try {
      const data = await apiPost<{
        accepted: boolean
        freeplay_id: string
        status: 'question_active' | 'awaiting_choice'
        question: Question
        result?: FreeplayResult
      }>('/freeplay/start', { language })
      setFreeplayId(data.freeplay_id)
      if (data.status === 'awaiting_choice' && data.result) {
        setAnswerFeedback(null)
        setFreeplayQuestion(data.question)
        setFreeplayQuestionKey((key) => key + 1)
        setFreeplayResult(data.result)
        setScreen('freeplay-result')
        return
      }
      setFreeplayQuestion(data.question)
      setFreeplayQuestionKey((key) => key + 1)
      freeplayInputReadyAt.current = Date.now() + 500
      setAnswerFeedback(null)
      setTimerActivatedQuestionId(null)
      setFreeplayResult(null)
      setAnswerLocked(false)
      setScreen('freeplay')
    } catch (error) {
      setStatusMessage(error instanceof Error ? error.message : 'Could not start Freeplay')
    }
  }

  const submitFreeplayAnswer = async (selectedIndex: number) => {
    if (Date.now() < freeplayInputReadyAt.current) return
    if (!freeplayId || !freeplayQuestion || answerLocked) return
    if (freeplayQuestion.media?.type === 'audio' && timerActivatedQuestionId !== freeplayQuestion.id) return
    setAnswerLocked(true)
    setStatusMessage('')
    try {
      const data = await apiPost<FreeplayResult & { accepted: boolean }>('/freeplay/answer', {
        freeplay_id: freeplayId,
        question_id: freeplayQuestion.id,
        selected_index: selectedIndex,
      })
      setAnswerFeedback({
        selectedIndex: data.selected_index,
        correctIndex: data.correct_index,
      })
      await new Promise((resolve) => window.setTimeout(resolve, 4000))
      setFreeplayResult(data)
      setStatusMessage('')
      setAnswerLocked(false)
      setScreen('freeplay-result')
    } catch (error) {
      if (error instanceof Error && error.message === 'QUESTION_TIME_EXPIRED') {
        await submitFreeplayNoAnswer(true)
        return
      }
      setAnswerLocked(false)
      setStatusMessage(error instanceof Error ? error.message : 'Answer failed')
    }
  }

  const submitFreeplayNoAnswer = async (answerAlreadyLocked = false) => {
    if (!freeplayId || !freeplayQuestion || (answerLocked && !answerAlreadyLocked)) return
    if (freeplayQuestion.media?.type === 'audio' && timerActivatedQuestionId !== freeplayQuestion.id) return
    setAnswerLocked(true)
    try {
      const data = await apiPost<FreeplayResult & { accepted: boolean }>('/freeplay/no-answer', {
        freeplay_id: freeplayId,
        question_id: freeplayQuestion.id,
      })
      setAnswerFeedback({
        selectedIndex: data.selected_index,
        correctIndex: data.correct_index,
      })
      await new Promise((resolve) => window.setTimeout(resolve, 4000))
      setFreeplayResult(data)
      setStatusMessage('')
      setAnswerLocked(false)
      setScreen('freeplay-result')
    } catch (error) {
      setAnswerLocked(false)
      setStatusMessage(error instanceof Error ? error.message : 'Timeout submit failed')
    }
  }

  const nextFreeplayQuestion = async () => {
    if (!freeplayId) return
    try {
      const data = await apiPost<{ accepted: boolean; question: Question }>('/freeplay/next', {
        freeplay_id: freeplayId,
      })
      setFreeplayQuestion(data.question)
      setFreeplayQuestionKey((key) => key + 1)
      freeplayInputReadyAt.current = Date.now() + 500
      setAnswerFeedback(null)
      setTimerActivatedQuestionId(null)
      setFreeplayResult(null)
      setAnswerLocked(false)
      setStatusMessage('')
      setScreen('freeplay')
    } catch (error) {
      setStatusMessage(error instanceof Error ? error.message : 'Could not load next question')
    }
  }

  useEffect(() => {
    if (screen !== 'result') return
    const timeout = window.setTimeout(() => setScreen('start'), 10000)
    return () => window.clearTimeout(timeout)
  }, [screen])

  useEffect(() => {
    if (screen !== 'freeplay-result') return
    const timeout = window.setTimeout(() => setScreen('start'), 15_000)
    return () => window.clearTimeout(timeout)
  }, [screen])

  // Deadline effect: once a question timer is activated, auto-submit no-answer at limit.
  useEffect(() => {
    if (screen !== 'challenge' || !challengeId || !question || answerLocked) return
    if (timerActivatedQuestionId !== question.id) return

    const limitMs = question.media?.type === 'audio' ? 12_000 : 10_000
    const timeoutId = window.setTimeout(() => {
      void submitNoAnswer()
    }, limitMs)

    return () => window.clearTimeout(timeoutId)
  }, [screen, challengeId, question, answerLocked, timerActivatedQuestionId])

  const startChallenge = async () => {
    try {
      await apiPost('/nicknames/validate', { nickname })
      const data = await apiPost<{
        accepted: boolean
        challenge_id: string
        questions_total: number
        first_question: Question
      }>('/challenges/start', { nickname, language })
      setChallengeId(data.challenge_id)
      setQuestionCount(data.questions_total)
      setQuestion(data.first_question)
      challengeInputReadyAt.current = Date.now() + 500
      setAnswerFeedback(null)
      setChallengeResult(null)
      setTimerActivatedQuestionId(null)
      setQuestionIndex(0)
      setAnswerLocked(false)
      setScreen('challenge')
    } catch (error) {
      setNicknameError(error instanceof Error ? error.message : 'Could not start challenge')
    }
  }

  const continueToChallengeStart = async () => {
    if (nicknameValidationInProgress.current) return
    if (nickname.length < 3 || nickname.length > 6) {
      setNicknameError(language === 'de' ? '3 bis 6 Buchstaben' : 'Use 3 to 6 letters')
      return
    }

    nicknameValidationInProgress.current = true
    setNicknameValidating(true)
    setNicknameError('')
    try {
      const validation = await apiPost<{ accepted: boolean }>('/nicknames/validate', { nickname })
      if (!validation.accepted) {
        setNicknameError(language === 'de' ? 'Name bereits vergeben' : 'Nickname is already taken')
        return
      }
      enterChallengeStart()
    } catch (error) {
      setNicknameError(error instanceof Error ? error.message : 'Could not validate nickname')
    } finally {
      nicknameValidationInProgress.current = false
      setNicknameValidating(false)
    }
  }

  const submitPin = async (value: string) => {
    setStatusMessage('')
    try {
      if (pinPurpose === 'availability') {
        const result = await apiPost<{ accepted: boolean; enabled: boolean }>(
          '/admin/challenge/availability',
          { enabled: availabilityPinTarget, pin: value },
        )
        setChallengeEnabled(result.enabled)
        setScreen('admin')
        setStatusMessage(language === 'de'
          ? (result.enabled ? 'Challenge aktiviert' : 'Challenge deaktiviert')
          : (result.enabled ? 'Challenge enabled' : 'Challenge disabled'))
      } else {
        await apiPost('/admin/login', { pin: value })
        if (pinReturnToStop) {
          setPinReturnToStop(false)
          setScreen('stop-confirm')
        } else {
          setScreen('admin')
          setAdminIndex(0)
          try {
            const availability = await apiGet<{ enabled: boolean }>('/admin/challenge/availability')
            setChallengeEnabled(availability.enabled)
          } catch (error) {
            setChallengeEnabled(null)
            setStatusMessage(error instanceof Error ? error.message : 'Could not load Challenge status')
          }
        }
      }
      setPinPurpose('login')
      setPin('')
      setPinDigit(0)
    } catch (error) {
      setStatusMessage(error instanceof Error ? error.message : 'Invalid PIN')
      setPin('')
      setPinDigit(0)
    }
  }

  const beginAvailabilityChange = () => {
    if (challengeEnabled === null) {
      setStatusMessage(language === 'de' ? 'Challenge-Status nicht verfügbar' : 'Challenge status unavailable')
      return
    }
    setAvailabilityPinTarget(!challengeEnabled)
    setPinPurpose('availability')
    setPin('')
    setPinDigit(0)
    setStatusMessage('')
    setScreen('pin')
  }

  const logoutAdmin = async () => {
    try {
      await apiPost('/admin/logout', {})
      setStatusMessage('')
      setScreen('start')
    } catch (error) {
      setStatusMessage(error instanceof Error ? error.message : 'Logout failed')
    }
  }

  const adminAction = async () => {
    if (adminIndex === 0) {
      beginAvailabilityChange()
      return
    }
    await logoutAdmin()
  }

  const stopChallenge = async () => {
    if (!challengeId) {
      setStatusMessage(language === 'de' ? 'Keine aktive Challenge' : 'No active challenge')
      setScreen('start')
      return
    }
    try {
      await apiPost('/admin/challenge/stop', { confirm: true, challenge_id: challengeId })
      setChallengeId(null)
      setQuestion(null)
      setTimerActivatedQuestionId(null)
      setStatusMessage(language === 'de' ? 'Challenge gestoppt' : 'Challenge stopped')
      setScreen('start')
    } catch (error) {
      setStatusMessage(error instanceof Error ? error.message : 'Stop failed')
      setScreen('admin')
    }
  }

  const confirmPinDigit = () => {
    const next = `${pin}${pinDigit}`
    setPin(next)
    if (next.length === 4) void submitPin(next)
  }

  const addSelectedNicknameLetter = () => {
    const selectedLetter = LETTER_ROWS[letterRow]?.[letterColumn]
    if (!selectedLetter) return

    setNickname((current) => current.length < 6 ? current + selectedLetter : current)
    setNicknameError('')
  }


  // 4) Central input router: maps arcade events to screen-specific actions.
  useArcadeInput(
    (input: LogicalInput) => {
      if (screen === 'start') {
        if (input === 'b1') {
          enterFreeplayStart()
          return
        }
        if (input === 'b2') {
          void openChallenge()
          return
        }
        if (input === 'b3') {
          toggleLanguage()
          return
        }
        if (input === 'b4') void openLeaderboard()
        return
      }

      if (screen === 'nickname') {
        if (nicknameValidating) return
        if (input === 'up') {
          setLetterRow((r) => {
            const nextRow = (r - 1 + LETTER_ROWS.length) % LETTER_ROWS.length
            setLetterColumn((c) => Math.min(c, LETTER_ROWS[nextRow].length - 1))
            return nextRow
          })
        }
        if (input === 'down') {
          setLetterRow((r) => {
            const nextRow = (r + 1) % LETTER_ROWS.length
            setLetterColumn((c) => Math.min(c, LETTER_ROWS[nextRow].length - 1))
            return nextRow
          })
        }
        if (input === 'left') setLetterColumn((c) => (c - 1 + LETTER_ROWS[letterRow].length) % LETTER_ROWS[letterRow].length)
        if (input === 'right') setLetterColumn((c) => (c + 1) % LETTER_ROWS[letterRow].length)
        if (input === 'b1') addSelectedNicknameLetter()
        if (input === 'b2') void continueToChallengeStart()
        if (input === 'b3') setNickname((value) => value.slice(0, -1))
        if (input === 'b4') setScreen('nickname-exit-confirm')
        return
      }

      if (screen === 'nickname-exit-confirm') {
        if (input === 'b1') {
          setNickname('')
          setNicknameError('')
          setLetterRow(1)
          setLetterColumn(0)
          setScreen('start')
        }
        if (input === 'b2') setScreen('nickname')
        return
      }

      if (screen === 'challenge-start') {
        if (!isChallengeStartInputReady()) return
        if (input === 'b1') void startChallenge()
        if (input === 'b2') returnFromChallengeStart()
        return
      }

      if (screen === 'pin') {
        if (input === 'up') setPinDigit((d) => (d - 1 + 10) % 10)
        if (input === 'down') setPinDigit((d) => (d + 1) % 10)
        if (input === 'left') setPinDigit((d) => (d - 1 + 10) % 10)
        if (input === 'right') setPinDigit((d) => (d + 1) % 10)
        if (input === 'b1') confirmPinDigit()
        return
      }

      if (screen === 'stop-confirm') {
        if (input === 'b2') void stopChallenge()
        return
      }

      if (screen === 'challenge') {
        if (input === 'b1') void submitAnswer(0)
        if (input === 'b2') void submitAnswer(1)
        if (input === 'b3') void submitAnswer(2)
        if (input === 'b4') void submitAnswer(3)
        return
      }

      if (screen === 'freeplay-start') {
        if (!isFreeplayStartInputReady()) return
        if (input === 'b1') void startFreeplay()
        if (input === 'b2') setScreen('start')
        return
      }

      if (screen === 'freeplay') {
        if (input === 'b1') void submitFreeplayAnswer(0)
        if (input === 'b2') void submitFreeplayAnswer(1)
        if (input === 'b3') void submitFreeplayAnswer(2)
        if (input === 'b4') void submitFreeplayAnswer(3)
        return
      }

      if (screen === 'freeplay-result') {
        if (input === 'b1') void nextFreeplayQuestion()
        if (input === 'b2') setScreen('start')
        return
      }

      if (screen === 'admin') {
        if (input === 'up') setAdminIndex((i) => (i - 1 + 2) % 2)
        if (input === 'down') setAdminIndex((i) => (i + 1) % 2)
        if (input === 'b1') void adminAction()
        return
      }

      if (screen === 'about-challenge') {
        if (input === 'b1' || input === 'b2') setScreen('start')
        return
      }

      if (screen === 'leaderboard') {
        if (input === 'b1') setScreen('start')
        return
      }

      if (screen === 'result') {
        if (input === 'b1') setScreen('start')
      }
    },
    () => {
      setPinReturnToStop(screen === 'challenge')
      setPin('')
      setPinDigit(0)
      setStatusMessage('')
      setTimerActivatedQuestionId(null)
      setScreen('pin')
    },
    screen === 'start' || screen === 'challenge',
  )

  useEffect(() => {
    if (screen !== 'start') {
      setHeronFrame(0)
      return
    }
    const timer = window.setInterval(() => setHeronFrame((frame) => (frame + 1) % 2), 500)
    return () => window.clearInterval(timer)
  }, [screen])

  // When the user returns to the start screen:
  // Clears any status message; 
  // Changes the LED state to idle.
  // Resets the consecutive-correct-answer streak to zero.
  useEffect(() => {
    if (screen === 'start') {
      setStatusMessage('')
      setTimerActivatedQuestionId(null)
    }
  }, [screen])

  useEffect(() => {
    if (screen !== 'start') return
    let lastTrack: string | null = null
    let tracks = [...ASSETS.audio.startPlaylist]
    let nextTrackIndex = 0
    let stopped = false
    let currentAudio: HTMLAudioElement | null = null

    const shuffleTracks = () => {
      const shuffled = [...ASSETS.audio.startPlaylist]
      for (let index = shuffled.length - 1; index > 0; index -= 1) {
        const swapIndex = Math.floor(Math.random() * (index + 1))
        ;[shuffled[index], shuffled[swapIndex]] = [shuffled[swapIndex], shuffled[index]]
      }
      if (shuffled.length > 1 && shuffled[0] === lastTrack) {
        ;[shuffled[0], shuffled[1]] = [shuffled[1], shuffled[0]]
      }
      return shuffled
    }

    const playNext = () => {
      if (stopped || tracks.length === 0) return
      if (nextTrackIndex >= tracks.length) {
        tracks = shuffleTracks()
        nextTrackIndex = 0
      }
      const track = tracks[nextTrackIndex++]
      lastTrack = track
      const audio = new Audio(track)
      currentAudio = audio
      audio.volume = 0.25
      audio.addEventListener('ended', playNext, { once: true })
      audio.addEventListener('error', playNext, { once: true })
      void audio.play().catch(() => undefined)
    }

    tracks = shuffleTracks()
    playNext()
    return () => {
      stopped = true
      currentAudio?.pause()
      if (currentAudio) currentAudio.currentTime = 0
    }
  }, [screen])

  const handleQuestionAudioUnavailable = async (
    screenName: 'challenge' | 'freeplay',
    sessionId: string | null,
    questionId: string,
    reason: AudioFailureReason,
  ) => {
    try {
      await apiPost('/client-errors/audio', {
        screen: screenName,
        session_id: sessionId,
        question_id: questionId,
        reason,
      })
    } catch (error) {
      console.error('Could not save question audio error to backend logs', error)
    } finally {
      setChallengeId(null)
      setQuestion(null)
      setFreeplayId(null)
      setFreeplayQuestion(null)
      setTimerActivatedQuestionId(null)
      setStatusMessage('')
      setScreen('start')
    }
  }

  // 5) Render tree: declarative screen selection based on current state.
  return (
    <main className="kiosk">
      {screen === 'start' && (
        <StartScreen
          language={language}
          heronFrame={heronFrame}
          statusMessage={statusMessage}
          onFreePlay={enterFreeplayStart}
          onChallenge={() => void openChallenge()}
          onToggleLanguage={toggleLanguage}
          onOpenLeaderboard={() => void openLeaderboard()}
        />
      )}

      {screen === 'about-challenge' && (
        <AboutChallengeScreen
          language={language}
          challengeEnabled={challengeEnabled}
          statusMessage={statusMessage}
          onBack={() => setScreen('start')}
        />
      )}

      {screen === 'nickname' && (
        <NicknameScreen
          language={language}
          nickname={nickname}
          nicknameError={nicknameError}
          isValidating={nicknameValidating}
          letterRow={letterRow}
          letterColumn={letterColumn}
          letterRows={LETTER_ROWS}
          onSelectLetter={(rowIndex, columnIndex) => {
            setLetterRow(rowIndex)
            setLetterColumn(columnIndex)
          }}
          onAddLetter={addSelectedNicknameLetter}
          onStartChallenge={() => void continueToChallengeStart()}
          onDeleteLetter={() => setNickname((value) => value.slice(0, -1))}
          onReturn={() => setScreen('nickname-exit-confirm')}
        />
      )}

      {screen === 'nickname-exit-confirm' && (
        <NicknameExitConfirmScreen
          language={language}
          onYes={() => {
            setNickname('')
            setLetterRow(1)
            setLetterColumn(0)
            setScreen('start')
          }}
          onNo={() => setScreen('nickname')}
        />
      )}

      {screen === 'challenge-start' && (
        <ChallengeStartScreen
          language={language}
          onStart={() => {
            if (isChallengeStartInputReady()) void startChallenge()
          }}
          onStartScreen={returnFromChallengeStart}
        />
      )}

      {screen === 'pin' && (
        <PinScreen
          language={language}
          pin={pin}
          pinDigit={pinDigit}
          statusMessage={statusMessage}
          onSelectDigit={setPinDigit}
          onConfirmDigit={confirmPinDigit}
        />
      )}

      {screen === 'admin' && (
        <AdminScreen
          adminIndex={adminIndex}
          challengeEnabled={challengeEnabled}
          language={language}
          statusMessage={statusMessage}
          onSelectAction={(index) => {
            setAdminIndex(index)
            if (index === 0) {
              beginAvailabilityChange()
            }
            if (index === 1) void logoutAdmin()
          }}
          onConfirm={() => void adminAction()}
        />
      )}

      {screen === 'challenge' && question && (
        <ChallengeScreen
          language={language}
          challengeId={challengeId}
          question={question}
          questionIndex={questionIndex}
          questionCount={questionCount}
          answerLocked={answerLocked}
          answerFeedback={answerFeedback}
          statusMessage={statusMessage}
          onStartAudioTimer={async (challengeId, questionId) => {
            await apiPost('/challenges/timer/start', {
              challenge_id: challengeId,
              question_id: questionId,
            })
          }}
          onTimerActivated={(questionId) => setTimerActivatedQuestionId(questionId)}
          onAudioUnavailable={(questionId, reason) =>
            handleQuestionAudioUnavailable('challenge', challengeId, questionId, reason)}
          onSubmitAnswer={(selectedIndex) => void submitAnswer(selectedIndex)}
        />
      )}

      {screen === 'challenge-result' && challengeResult && (
        <ChallengeResultScreen
          language={language}
          outcome={challengeResult.outcome}
          hasNextQuestion={challengeResult.hasNextQuestion}
        />
      )}

      {screen === 'freeplay-start' && (
        <FreeplayStartScreen
          language={language}
          onStart={() => {
            if (isFreeplayStartInputReady()) void startFreeplay()
          }}
          onStartScreen={() => {
            if (isFreeplayStartInputReady()) setScreen('start')
          }}
        />
      )}

      {screen === 'freeplay' && freeplayQuestion && (
        <FreeplayScreen
          key={freeplayQuestionKey}
          language={language}
          question={freeplayQuestion}
          questionKey={freeplayQuestionKey}
          answerLocked={answerLocked}
          answerFeedback={answerFeedback}
          statusMessage={statusMessage}
          onStartAudioTimer={async (questionId) => {
            if (!freeplayId) throw new Error('FREEPLAY_SESSION_NOT_FOUND')
            await apiPost('/freeplay/timer/start', {
              freeplay_id: freeplayId,
              question_id: questionId,
            })
          }}
          onTimerActivated={(questionId) => setTimerActivatedQuestionId(questionId)}
          onAudioUnavailable={(questionId, reason) =>
            handleQuestionAudioUnavailable('freeplay', freeplayId, questionId, reason)}
          onSubmitAnswer={(selectedIndex) => void submitFreeplayAnswer(selectedIndex)}
          onTimeUp={() => void submitFreeplayNoAnswer()}
        />
      )}

      {screen === 'freeplay-result' && freeplayQuestion && freeplayResult && (
        <FreeplayResultScreen
          language={language}
          question={freeplayQuestion}
          result={freeplayResult}
          onNewQuestion={() => void nextFreeplayQuestion()}
          onBackToStart={() => setScreen('start')}
        />
      )}

      {screen === 'leaderboard' && (
        <LeaderboardScreen
          language={language}
          records={leaderboard}
          onBackToStart={() => setScreen('start')}
        />
      )}

      {screen === 'result' && result && (
        <ResultScreen
          language={language}
          result={result}
          onBackToStart={() => setScreen('start')}
        />
      )}

      {screen === 'stop-confirm' && (
        <StopConfirmScreen
          language={language}
          onConfirm={() => void stopChallenge()}
        />
      )}
    </main>
  )
}

export default App
