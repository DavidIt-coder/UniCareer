import type { Student, Profile, ProfileResult, Direction, Recommendation, Preparation,
  SearchRequest, Selection, Turn, Reply } from '../types'

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch('/api/' + path, init)
  if (!response.ok) {
    const { detail } = await response.json().catch(() => ({}))
    if (typeof detail === 'string') throw new Error(detail)
    if (Array.isArray(detail)) throw new Error('请核对输入格式或长度（' + detail[0]?.loc?.join('.') + '）。')
    throw new Error('服务请求失败（' + response.status + '），请稍后重试。')
  }
  return response.json()
}

// 推荐请求包含多次串行工具调用，由后端控制每次调用的超时。
function post<T>(path: string, body: unknown) {
  return request<T>(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
}

export const api = {
  health: () => request<{ mode: 'live'; model_available: boolean; amap_configured: boolean;
    tavily_configured: boolean; campus_transport: string }>('health'),
  async upload(file: File): Promise<string> {
    const body = new FormData()
    body.append('file', file)
    return (await request<{ text: string }>('attachments', { method: 'POST', body })).text
  },
  chat: (student: Student, history: Turn[], message: string) =>
    post<Reply>('chat', { student, history, message }),
  profile: (student: Student) => post<ProfileResult>('profile', student),
  directions: (profile: Profile) => post<Direction[]>('directions?confirmed=true', profile),
  recommend: (data: SearchRequest) => post<Recommendation[]>('recommendations', data),
  confirmPlace: (data: Selection, index: number) =>
    post<Recommendation>('confirm-place?index=' + index, data),
  prepare: (data: Selection) => post<Preparation>('preparation', data),
  followup: (data: Selection, question: string) =>
    post<{ answer: string }>('followup', { ...data, question }),
}
