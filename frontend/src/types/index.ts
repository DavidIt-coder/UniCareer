export interface Student {
  school: string
  campus: string
  major: string
  city: string
  experience: string
  availability: string
  goal: string
  preference: string
}

export interface Profile extends Student {
  summary: string
}

export interface Direction {
  name: string
  work: string
  gap: string
}

export interface Recommendation {
  id: string
  title: string
  company: string
  city: string
  salary: string
  requirement: string
  verdict: '优先推荐' | '可以考虑' | '待确认' | '暂不推荐'
  reason: string
}

export interface Preparation {
  interview: string
  learning: string
  resume: string
}
