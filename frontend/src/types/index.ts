export interface Skill {
  name: string
  level: '学过' | '使用过' | '待确认'
  evidence: string
}

export interface Student {
  school: string
  campus: string
  major: string
  grade: string
  education: string
  courses: string[]
  skills: Skill[]
  experience: string
  city: string
  availability: string
  goal: string
  preference: string
  commute_origin: string
  hard_conditions: string[]
  soft_preferences: string[]
}

export interface Profile extends Student { summary: string }
export interface ProfileResult {
  profile: Profile
  question: string | null
  ready: boolean
}

export interface Direction {
  name: string
  reason: string
  work: string
  gap: string
  keywords: string[]
}

export interface SearchRequest {
  profile: Profile
  directions: string[]
  keywords?: Record<string, string[]>
}

export interface Job {
  id: string
  title: string
  company: string
  city: string
  salary: string
  requirement: string
  source_url: string | null
  batch: string | null
  grad_year: string | null
  publish_date: string | null
  jd: string | null
  address: string | null
  attendance: string | null
  deadline: string | null
  queried_at: string | null
  work_mode: '线下' | '线上' | '混合' | '未知'
}

export interface Location { longitude: number; latitude: number }
export interface Place {
  name: string
  address: string
  location: Location
  citycode: string
}
export interface Evidence {
  field: 'salary' | 'attendance' | 'address'
  value: string
  title: string
  url: string
}
export interface Commute {
  origin: string
  destination: string
  origin_location: Location | null
  destination_location: Location | null
  distance_km: number | null
  duration_minutes: number | null
  transport: string
  address_status: '明确' | '预估' | '待确认'
}

export interface Recommendation extends Job {
  verdict: '优先推荐' | '可以考虑' | '待确认' | '暂不推荐'
  reason: string
  commute: Commute | null
  places: Place[]
  evidence: Evidence[]
  strengths: string[]
  gaps: string[]
  conflicts: string[]
  unknowns: string[]
}

export interface Selection { profile: Profile; job: Recommendation }
export interface Preparation {
  interview: string
  learning: string
  resume: string
  strengths: string[]
  gaps: string[]
}
export interface Turn { role: 'user' | 'assistant'; content: string }
export interface Reply {
  student: Student
  answer: string
  result: ProfileResult
  directions: Direction[]
}
