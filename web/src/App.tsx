import { useEffect, useRef, useState } from 'react'
import './App.css'
import { ASSETS } from './assets'

type Language = 'en' | 'de'
type Screen = 'start' | 'nickname' | 'challenge' | 'result' | 'leaderboard' | 'pin' | 'admin' | 'stop-confirm'

type Question = {
  id: string
  position: number
  difficulty: string
  media: { type: string; format: string; src: string; replayable: boolean } | null
  image: string | null
  prompt: string
  answers: string[]
}

type LeaderboardRecord = {
  nickname: string
  score: number
  timestamp_utc: string
}

type Result = {
  run_id: string
  nickname: string
  total_score: number
  total_correct: number
  questions_total: number
  placement: number
  top_10: LeaderboardRecord[]
}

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

function App() {
  const [screen, setScreen] = useState<Screen>('start')
  const [language, setLanguage] = useState<Language>(() => {
    const saved = localStorage.getItem('birdquiz-language')
    return saved === 'de' ? 'de' : 'en'
  })
  const [nickname, setNickname] = useState('')
  const [letterRow, setLetterRow] = useState(1)
  const [letterColumn, setLetterColumn] = useState(0)
  const [nicknameError, setNicknameError] = useState('')
  const [pin, setPin] = useState('')
  const [pinDigit, setPinDigit] = useState(0)
  const [adminIndex, setAdminIndex] = useState(0)
  const [challengeId, setChallengeId] = useState<string | null>(null)
  const [question, setQuestion] = useState<Question | null>(null)
  const [questionIndex, setQuestionIndex] = useState(0)
  const [questionCount, setQuestionCount] = useState(0)
  const [answerIndex, setAnswerIndex] = useState(0)
  const [result, setResult] = useState<Result | null>(null)
  const [leaderboard, setLeaderboard] = useState<LeaderboardRecord[]>([])
  const [statusMessage, setStatusMessage] = useState('')
  const [ledState, setLedState] = useState<'idle' | 'correct' | 'wrong' | 'rainbow'>('idle')
  const [heronFrame, setHeronFrame] = useState(0)
  const [answerLocked, setAnswerLocked] = useState(false)
  const correctStreak = useRef(0)
  const [pinReturnToStop, setPinReturnToStop] = useState(false)
  const mHeldAt = useRef<number | null>(null)
  const mTimer = useRef<number | null>(null)

  useEffect(() => {
    localStorage.setItem('birdquiz-language', language)
  }, [language])

  const toggleLanguage = () => setLanguage((current) => (current === 'en' ? 'de' : 'en'))

  const loadLeaderboard = async () => {
    const response = await fetch(`${API}/leaderboard/local`)
    const data = await response.json()
    setLeaderboard(data.records || [])
  }

  const openLeaderboard = async () => {
    await loadLeaderboard()
    setScreen('leaderboard')
  }

  const submitAnswer = async (selectedIndex: number) => {
    if (!challengeId || !question || answerLocked) return
    setAnswerLocked(true)
    setStatusMessage('')
    try {
      const data = await apiPost<{
        accepted: boolean
        is_correct: boolean
        awarded_score: number
        next_question: Question | null
      }>('/challenges/answer', {
        challenge_id: challengeId,
        question_id: question.id,
        selected_index: selectedIndex,
      })
      if (data.is_correct) {
        correctStreak.current += 1
        setLedState(correctStreak.current >= 3 ? 'rainbow' : 'correct')
      } else {
        correctStreak.current = 0
        setLedState('wrong')
      }
      setStatusMessage(data.is_correct ? (language === 'de' ? 'Richtig!' : 'Correct!') : (language === 'de' ? 'Falsch' : 'Wrong'))
      await new Promise((resolve) => window.setTimeout(resolve, 350))
      setLedState('idle')
      if (data.next_question) {
        setQuestion(data.next_question)
        setQuestionIndex((current) => current + 1)
        setAnswerIndex(0)
        setStatusMessage('')
        setAnswerLocked(false)
      } else {
        await finishChallenge()
        setAnswerLocked(false)
      }
    } catch (error) {
      setAnswerLocked(false)
      setLedState('wrong')
      setStatusMessage(error instanceof Error ? error.message : 'Answer failed')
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

  useEffect(() => {
    if (screen !== 'result') return
    const timeout = window.setTimeout(() => setScreen('start'), 10000)
    return () => window.clearTimeout(timeout)
  }, [screen])

  const startChallenge = async () => {
    setNicknameError('')
    if (nickname.length < 3 || nickname.length > 6) {
      setNicknameError(language === 'de' ? '3 bis 6 Buchstaben' : 'Use 3 to 6 letters')
      return
    }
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
      setQuestionIndex(0)
      setAnswerIndex(0)
      setScreen('challenge')
    } catch (error) {
      setNicknameError(error instanceof Error ? error.message : 'Could not start challenge')
    }
  }

  const submitPin = async (value: string) => {
    setStatusMessage('')
    try {
      await apiPost('/admin/login', { pin: value })
      if (pinReturnToStop) {
        setPinReturnToStop(false)
        setScreen('stop-confirm')
      } else {
        setScreen('admin')
        setAdminIndex(0)
      }
      setPin('')
      setPinDigit(0)
    } catch (error) {
      setStatusMessage(error instanceof Error ? error.message : 'Invalid PIN')
      setPin('')
      setPinDigit(0)
    }
  }

  const confirmPinDigit = () => {
    const next = `${pin}${pinDigit}`
    setPin(next)
    if (next.length === 4) void submitPin(next)
  }

  const adminAction = async () => {
    if (adminIndex === 0) {
      setScreen('nickname')
      setNickname('')
      setNicknameError('')
      return
    }
    if (adminIndex === 1) {
      if (!challengeId) {
        setStatusMessage('No active challenge')
        return
      }
      setScreen('stop-confirm')
      return
    }
    await apiPost('/admin/logout', {})
    setScreen('start')
  }

  const stopChallenge = async () => {
    try {
      await apiPost('/admin/challenge/stop', { confirm: true })
      setChallengeId(null)
      setQuestion(null)
      setStatusMessage(language === 'de' ? 'Challenge gestoppt' : 'Challenge stopped')
      setScreen('start')
    } catch (error) {
      setStatusMessage(error instanceof Error ? error.message : 'Stop failed')
      setScreen('admin')
    }
  }

  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.repeat) return
      const key = event.key.toLowerCase()

      if (key === 'm' && screen === 'start') {
        mHeldAt.current = Date.now()
        mTimer.current = window.setTimeout(() => {
          setScreen('pin')
          setPin('')
          setPinDigit(0)
          setStatusMessage('')
        }, 3000)
        return
      }

      if (screen === 'start') {
        if (key === '1') return
        if (key === '2') {
          setScreen('nickname')
          setNickname('')
          setNicknameError('')
          return
        }
        if (key === '3') {
          toggleLanguage()
          return
        }
        if (key === '4') void openLeaderboard()
        return
      }

      if (screen === 'nickname') {
        if (key === 'arrowup') {
          setLetterRow((r) => {
            const nextRow = (r - 1 + LETTER_ROWS.length) % LETTER_ROWS.length
            setLetterColumn((c) => Math.min(c, LETTER_ROWS[nextRow].length - 1))
            return nextRow
          })
        }
        if (key === 'arrowdown') {
          setLetterRow((r) => {
            const nextRow = (r + 1) % LETTER_ROWS.length
            setLetterColumn((c) => Math.min(c, LETTER_ROWS[nextRow].length - 1))
            return nextRow
          })
        }
        if (key === 'arrowleft') setLetterColumn((c) => (c - 1 + LETTER_ROWS[letterRow].length) % LETTER_ROWS[letterRow].length)
        if (key === 'arrowright') setLetterColumn((c) => (c + 1) % LETTER_ROWS[letterRow].length)
        if (key === '1' && nickname.length < 6) {
          setNickname((value) => value + LETTER_ROWS[letterRow][letterColumn])
          setNicknameError('')
        }
        if (key === '2') void startChallenge()
        if (key === '3') setNickname((value) => value.slice(0, -1))
        if (key === '4') setNickname((value) => value.slice(0, -1))
        return
      }

      if (screen === 'pin') {
        if (key === 'arrowup') setPinDigit((d) => (d - 1 + 10) % 10)
        if (key === 'arrowdown') setPinDigit((d) => (d + 1) % 10)
        if (key === 'arrowleft') setPinDigit((d) => (d - 1 + 10) % 10)
        if (key === 'arrowright') setPinDigit((d) => (d + 1) % 10)
        if (key === '1') confirmPinDigit()
        return
      }

      if (screen === 'stop-confirm') {
        if (key === '1') setScreen(challengeId ? 'challenge' : 'admin')
        if (key === '2') void stopChallenge()
        return
      }

      if (screen === 'challenge') {
        if (key === 'm') {
          setPinReturnToStop(true)
          setPin('')
          setPinDigit(0)
          setStatusMessage('')
          setScreen('pin')
          return
        }
        if (key === '1') void submitAnswer(0)
        if (key === '2') void submitAnswer(1)
        if (key === '3') void submitAnswer(2)
        if (key === '4') void submitAnswer(3)
        if (key === 'arrowup') setAnswerIndex((i) => (i - 1 + 4) % 4)
        if (key === 'arrowdown') setAnswerIndex((i) => (i + 1) % 4)
        return
      }

      if (screen === 'admin') {
        if (key === 'arrowup') setAdminIndex((i) => (i - 1 + 3) % 3)
        if (key === 'arrowdown') setAdminIndex((i) => (i + 1) % 3)
        if (key === '1') void adminAction()
        return
      }

      if (screen === 'leaderboard' || screen === 'result') {
        if (key === '2' || key === '4') setScreen('start')
      }
    }

    const handleKeyUp = (event: KeyboardEvent) => {
      if (event.key.toLowerCase() === 'm' && mTimer.current !== null) {
        window.clearTimeout(mTimer.current)
        mTimer.current = null
      }
      mHeldAt.current = null
    }

    window.addEventListener('keydown', handleKeyDown)
    window.addEventListener('keyup', handleKeyUp)
    return () => {
      window.removeEventListener('keydown', handleKeyDown)
      window.removeEventListener('keyup', handleKeyUp)
      if (mTimer.current !== null) window.clearTimeout(mTimer.current)
    }
  })

  useEffect(() => {
    if (screen !== 'start') {
      setHeronFrame(0)
      return
    }
    const timer = window.setInterval(() => setHeronFrame((frame) => (frame + 1) % 2), 500)
    return () => window.clearInterval(timer)
  }, [screen])

  useEffect(() => {
    if (screen !== 'start') return
    const audio = new Audio(ASSETS.audio.attract)
    audio.loop = true
    audio.volume = 0.25
    void audio.play().catch(() => undefined)
    return () => {
      audio.pause()
      audio.currentTime = 0
    }
  }, [screen])

  useEffect(() => {
    if (screen !== 'challenge' || !question?.media) return
    const source = question.media.src
      ? `/${question.media.src}`
      : ASSETS.audio.attract
    const audio = new Audio(source)
    audio.volume = 0.25
    void audio.play().catch(() => undefined)
    return () => {
      audio.pause()
      audio.currentTime = 0
    }
  }, [screen, question?.id])

  useEffect(() => {
    if (screen === 'start') {
      setStatusMessage('')
      setLedState('idle')
      correctStreak.current = 0
    }
  }, [screen])

  return (
    <main className={`kiosk led-${ledState}`}>
      {screen === 'start' && (
        <section
          className="start-screen screen"
          style={{
            backgroundImage:
              `linear-gradient(rgba(8, 38, 54, 0.2), rgba(8, 38, 54, 0.45)), url('${ASSETS.startScreen.background}')`,
          }}
        >
          <h1>WHAT BIRD IS IT?</h1>
          <img
            className="heron"
            src={ASSETS.animation.heronFrames[heronFrame]}
            alt="Heron"
          />
          <div className="start-actions">
            <button onClick={() => undefined}><span>B1</span>{language === 'de' ? 'Freies Spiel' : 'Free Play'}</button>
            <button onClick={() => { setScreen('nickname'); setNickname(''); setNicknameError('') }}><span>B2</span>Challenge</button>
            <button onClick={toggleLanguage}><span>B3</span>DE / ENG</button>
            <button onClick={() => void openLeaderboard()}><span>B4</span>{language === 'de' ? 'Bestenliste' : 'Leaderboard'}</button>
          </div>
          {statusMessage && <p className="status">{statusMessage}</p>}
        </section>
      )}

      {screen === 'nickname' && (
        <section className="screen nickname-screen">
          <h1>{language === 'de' ? 'Spitzname' : 'Nickname'}</h1>
          <div className="nickname-value">{nickname || '___'}</div>
          <div className="letter-grid">
            {LETTER_ROWS.map((row, rowIndex) => (
              <div className="letter-row" key={row}>
                {[...row].map((letter, columnIndex) => (
                  <button
                    key={`${row}-${letter}`}
                    className={letterRow === rowIndex && letterColumn === columnIndex ? 'selected' : ''}
                    onClick={() => { setLetterRow(rowIndex); setLetterColumn(columnIndex) }}
                  >{letter}</button>
                ))}
              </div>
            ))}
          </div>
          <div className="nickname-actions">
            <button onClick={() => { if (nickname.length < 6) setNickname((value) => value + LETTER_ROWS[letterRow][letterColumn]) }}>B1 {language === 'de' ? 'Buchstabe' : 'Add letter'}</button>
            <button onClick={() => void startChallenge()}>B2 {language === 'de' ? 'Start' : 'Start'}</button>
            <button onClick={() => setNickname((value) => value.slice(0, -1))}>B3 {language === 'de' ? 'Löschen' : 'Delete'}</button>
          </div>
          {nicknameError && <p className="error">{nicknameError}</p>}
        </section>
      )}

      {screen === 'pin' && (
        <section className="screen pin-screen">
          <h1>{language === 'de' ? 'Admin-PIN' : 'Admin PIN'}</h1>
          <div className="pin-value">{pin.padEnd(4, '_')}</div>
          <div className="digit-grid">
            {[0, 1, 2, 3, 4, 5, 6, 7, 8, 9].map((digit) => (
              <button key={digit} className={pinDigit === digit ? 'selected' : ''} onClick={() => setPinDigit(digit)}>{digit}</button>
            ))}
          </div>
          <button className="confirm-button" onClick={confirmPinDigit}>B1 {language === 'de' ? 'Ziffer bestätigen' : 'Confirm digit'}</button>
          {statusMessage && <p className="error">{statusMessage}</p>}
        </section>
      )}

      {screen === 'admin' && (
        <section className="screen admin-screen">
          <h1>Admin</h1>
          {['Start Challenge', 'Stop Challenge', 'Back'].map((label, index) => (
            <button key={label} className={adminIndex === index ? 'selected admin-row' : 'admin-row'} onClick={() => { setAdminIndex(index); if (index === 0) { setScreen('nickname'); setNickname(''); } if (index === 2) void apiPost('/admin/logout', {}).then(() => setScreen('start')) }}>{label}</button>
          ))}
          <button className="confirm-button" onClick={() => void adminAction()}>B1 Confirm</button>
          {statusMessage && <p className="status">{statusMessage}</p>}
        </section>
      )}

      {screen === 'challenge' && question && (
        <section className="screen challenge-screen">
          <div className="question-progress">{questionIndex + 1} / {questionCount}</div>
          <h1>{question.prompt}</h1>
          {question.image && <img className="answer-image" src={`/${question.image}`} alt="Bird" />}
          {question.media && <audio autoPlay controls src={question.media.src ? `/${question.media.src}` : ASSETS.audio.attract} />}
          <div className="answer-grid">
            {question.answers.map((answer, index) => (
              <button key={answer} className={answerIndex === index ? 'selected' : ''} onClick={() => void submitAnswer(index)}><span>B{index + 1}</span>{answer}</button>
            ))}
          </div>
          {statusMessage && <p className="status">{statusMessage}</p>}
        </section>
      )}

      {screen === 'leaderboard' && (
        <section className="screen leaderboard-screen">
          <h1>{language === 'de' ? 'Lokale Bestenliste' : 'Local Leaderboard'}</h1>
          <ol className="leaderboard-list">
            {leaderboard.map((record, index) => (
              <li key={`${record.nickname}-${record.timestamp_utc}`}><span>{index + 1}</span><strong>{record.nickname}</strong><b>{record.score}</b></li>
            ))}
          </ol>
          <button className="back-button" onClick={() => setScreen('start')}>B2 / B4 {language === 'de' ? 'Zum Start' : 'Back to start'}</button>
        </section>
      )}

      {screen === 'result' && result && (
        <section className="screen result-screen">
          <h1>{language === 'de' ? 'Ergebnis' : 'Result'}</h1>
          <div className="final-score">{result.total_score}</div>
          <p>{language === 'de' ? `Du bist auf Platz ${result.placement}` : `You're on ${result.placement} place`}</p>
          <ol className="podium leaderboard-list">
            {result.top_10.map((record, index) => (
              <li key={`${record.nickname}-${record.timestamp_utc}`}><span>{index + 1}</span><strong>{record.nickname}</strong><b>{record.score}</b></li>
            ))}
          </ol>
          <button className="back-button" onClick={() => setScreen('start')}>{language === 'de' ? 'Zum Start' : 'Back to start'}</button>
        </section>
      )}

      {screen === 'stop-confirm' && (
        <section className="screen stop-confirm-screen">
          <h1>{language === 'de' ? 'Challenge stoppen?' : 'Stop challenge?'}</h1>
          <div className="stop-confirm-actions">
            <button onClick={() => { setScreen(challengeId ? 'challenge' : 'admin') }}><span>B1</span>{language === 'de' ? 'Nein' : 'No'}</button>
            <button onClick={() => void stopChallenge()}><span>B2</span>{language === 'de' ? 'Ja, stoppen' : 'Yes, stop'}</button>
          </div>
        </section>
      )}
    </main>
  )
}

export default App
