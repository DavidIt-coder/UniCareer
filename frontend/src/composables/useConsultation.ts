import { computed, shallowRef, ref } from 'vue'
import { api, type Turn } from '../services/api'
import type { Student, Direction, Recommendation, Preparation } from '../types'

export const empty: Student = {
  school: '', campus: '', major: '', city: '', experience: '', availability: '', goal: '', preference: '',
}

interface Message extends Turn {
  directions?: Direction[]
  jobs?: Recommendation[]
}

const storageKey = 'unicareer.student.v1'
export const today = () => new Date().toLocaleDateString('sv-SE')

function readSaved() {
  const defaults = { school: '', campus: '', major: '', experience: '', timetable: '', until: '' }
  try {
    const values = JSON.parse(localStorage.getItem(storageKey) || '{}')
    for (const key of Object.keys(defaults) as (keyof typeof defaults)[]) {
      if (typeof values[key] === 'string') defaults[key] = values[key]
    }
  } catch { /* 本地存储不可用时仍允许聊天 */ }
  if (defaults.until < today()) defaults.timetable = defaults.until = ''
  return defaults
}

export function useConsultation() {
  const saved = shallowRef(readSaved())
  function restored(): Student {
    const { school, campus, major, experience } = saved.value
    return { ...empty, school, campus, major, experience }
  }

  const student = shallowRef(restored())
  const messages = ref<Message[]>([])
  const pending = shallowRef('')
  const error = shallowRef('')
  const draft = shallowRef('')
  const useModel = shallowRef(false)
  const profile = computed(() => ({ ...student.value, summary: student.value.major || '探索方向' }))
  const hasSaved = computed(() => Object.values(saved.value).some(Boolean))

  function save(value: Student, timetable: string, until: string) {
    const { school, campus, major, experience } = value
    const record = { school, campus, major, experience, timetable, until: timetable ? until : '' }
    try {
      localStorage.setItem(storageKey, JSON.stringify(record))
      saved.value = record
      student.value = value
      error.value = ''
      return true
    } catch {
      error.value = '浏览器无法保存资料，请检查本地存储权限。'
      return false
    }
  }

  function reset(clear = false) {
    if (pending.value) return
    if (clear) localStorage.removeItem(storageKey)
    saved.value = readSaved()
    student.value = restored()
    messages.value = []
    draft.value = error.value = ''
    useModel.value = false
  }

  async function run(label: string, action: () => Promise<void>) {
    if (pending.value) return
    pending.value = label
    error.value = ''
    try { await action() }
    catch (e) {
      error.value = e instanceof Error && e.name === 'Error' ? e.message : '请求失败，请检查服务后重试。'
    } finally { pending.value = '' }
  }

  function send(text = draft.value) {
    const message = text.trim()
    if (!message) return
    return run('正在梳理你的需求…', async () => {
      const history = messages.value.slice(-16).map(({ role, content }) => ({ role, content }))
      const reply = await api.chat(student.value, history, message, useModel.value)
      student.value = reply.student
      messages.value.push({ role: 'user', content: message },
        { role: 'assistant', content: reply.answer, directions: reply.directions })
      draft.value = ''
    })
  }

  function search(names: string[]) {
    return run('正在生成示例岗位…', async () => {
      const jobs = await api.recommend(profile.value, names)
      const details = jobs.map(j => [j.title, j.company, j.city, j.salary, j.requirement, j.reason].join(' · '))
      messages.value.push({ role: 'user', content: '看看这些方向的岗位：' + names.join('、') },
        { role: 'assistant', content: '以下仅为虚构岗位，供体验筛选流程。\n' + details.join('\n'), jobs })
    })
  }

  function prepare(job: Recommendation) {
    return run('正在整理建议…', async () => {
      const p: Preparation = await api.prepare(profile.value, job)
      messages.value.push({ role: 'user', content: job.title + '怎么准备？' },
        { role: 'assistant', content: [p.interview, p.learning, p.resume].join('\n') })
    })
  }

  function upload(file: File, kind: string) {
    return run('正在本机提取文字…', async () => {
      if (file.size > 8 * 1024 * 1024) throw new Error('文件请控制在 8 MB 以内。')
      const text = await api.upload(file)
      draft.value = [draft.value, '【' + kind + '】', text].filter(Boolean).join('\n')
    })
  }

  return { student, saved, messages, pending, error, draft, useModel, hasSaved,
    save, reset, send, search, prepare, upload }
}
