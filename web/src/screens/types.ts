export type Language = 'en' | 'de'

export type AudioFailureReason =
  | 'missing_source'
  | 'load_error'
  | 'playback_timeout'
  | 'timer_start_failed'

export type Screen =
  | 'start'
  | 'about-challenge'
  | 'nickname'
  | 'nickname-exit-confirm'
  | 'challenge-start'
  | 'challenge'
  | 'challenge-result'
  | 'freeplay-start'
  | 'freeplay'
  | 'freeplay-result'
  | 'result'
  | 'leaderboard'
  | 'pin'
  | 'admin'
  | 'stop-confirm'

export type Question = {
  id: string
  position: number
  difficulty: string
  media: { type: string; format: string; src?: string | null; replayable: boolean } | null
  image: string | null
  prompt: string
  answers: string[]
}

export type AnswerFeedback = {
  selectedIndex: number | null
  correctIndex: number
}

export type FreeplayResult = {
  answered: boolean
  selected_index: number | null
  is_correct: boolean
  correct_index: number
  correct_answer: string
}

export type LeaderboardRecord = {
  nickname: string
  score: number
  timestamp_utc: string
}

export type Result = {
  run_id: string
  nickname: string
  total_score: number
  total_correct: number
  questions_total: number
  placement: number
  top_10: LeaderboardRecord[]
}
