export type Language = 'en' | 'de'

export type Screen =
  | 'start'
  | 'nickname'
  | 'challenge'
  | 'result'
  | 'leaderboard'
  | 'pin'
  | 'admin'
  | 'stop-confirm'

export type Question = {
  id: string
  position: number
  difficulty: string
  media: { type: string; format: string; src: string; replayable: boolean } | null
  image: string | null
  prompt: string
  answers: string[]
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
