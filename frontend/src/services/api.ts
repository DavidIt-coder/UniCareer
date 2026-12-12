import type { Student, Profile, Direction, Recommendation, Preparation } from '../types'

async function post<T>(path: string, body: unknown): Promise<T> {
  const response = await fetch('/api/' + path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
    signal: AbortSignal.timeout(65000),
  })
  if (!response.ok) throw await failure(response)
  return response.json()
}

async function failure(response: Response) {
  const body = await response.json().catch(() => ({}))
  return new Error(typeof body.detail === 'string' ? body.detail : '请求失败，请检查输入长度或后端服务。')
}

export interface Turn {
  role: 'user' | 'assistant'
  content: string
}

export const api = {
  async upload(file: File): Promise<string> {
    const body = new FormData()
    body.append('file', file)
    const response = await fetch('/api/attachments', { method: 'POST', body, signal: AbortSignal.timeout(90000) })
    if (!response.ok) throw await failure(response)
    return (await response.json()).text
  },
  chat: (student: Student, history: Turn[], message: string, use_model: boolean) =>
    post<{ student: Student; answer: string; directions: Direction[] }>('chat', { student, history, message, use_model }),
  profile: (student: Student) => post<Profile>('profile', student),
  directions: (profile: Profile) => post<Direction[]>('directions', profile),
  recommend: (profile: Profile, directions: string[]) =>
    post<Recommendation[]>('recommendations', { profile, directions }),
  prepare: (profile: Profile, job: Recommendation) =>
    post<Preparation>('preparation', { profile, job }),
  followup: (profile: Profile, job: Recommendation, question: string) =>
    post<{ answer: string }>('followup', { profile, job, question }),
}
