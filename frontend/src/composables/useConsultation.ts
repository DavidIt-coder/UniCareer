import { computed, shallowRef, ref } from 'vue'
import { api } from '../services/api'
import type { Student, ProfileResult, Profile, Direction, Recommendation, Preparation, Turn } from '../types'

const empty: Student = {
  school: '', campus: '', major: '', grade: '', education: '', courses: [], skills: [],
  experience: '', city: '', availability: '', goal: '', preference: '', commute_origin: '',
  hard_conditions: [], soft_preferences: [],
}

const storageKey = 'unicareer.student.v1'
export const today = () => new Date().toLocaleDateString('sv-SE')

function persistent({ school, campus, major, experience, courses, skills }: Student) {
  return { school, campus, major, experience, courses, skills }
}

function readSaved() {
  const defaults = { ...persistent(empty), timetable: '', until: '' }
  try {
    const data = JSON.parse(localStorage.getItem(storageKey) || '{}')
    for (const key of ['school', 'campus', 'major', 'experience', 'timetable', 'until'] as const) {
      if (typeof data[key] === 'string') defaults[key] = data[key]
    }
    if (Array.isArray(data.courses)) defaults.courses = data.courses.filter((v: unknown) => typeof v === 'string')
    if (Array.isArray(data.skills)) defaults.skills = data.skills.filter((v: Student['skills'][number]) =>
      typeof v?.name === 'string' && typeof v.evidence === 'string' && ['学过','使用过','待确认'].includes(v.level))
  } catch { /* 禁用本机存储时仍可对话 */ }
  if (defaults.until < today()) defaults.timetable = defaults.until = ''
  return defaults
}

export function useConsultation() {
  const saved = shallowRef(readSaved())
  function restored(): Student {
    const { timetable, until, ...base } = saved.value
    return { ...empty, ...base }
  }
  const student = shallowRef(restored())

  const step = ref(student.value.school && student.value.major ? 2 : 1)
  const pending = ref('')
  const error = ref('')
  const files = shallowRef<File[]>([])
  const review = shallowRef<ProfileResult>()
  const directions = ref<Direction[]>([])
  const selectedDirections = ref<string[]>([])
  const recommendations = ref<Recommendation[]>([])
  const selectedJob = ref<Recommendation>()
  const preparation = ref<Preparation>()
  const answers = ref<string[]>([])
  const question = ref('')
  const answer = ref('')
  const furthest = computed(() => preparation.value ? 5 : recommendations.value.length ? 4 :
    directions.value.length ? 3 : student.value.school && student.value.major ? 2 : 1)

  function go(n: number) {
    if (pending.value || n > furthest.value) return
    step.value = n
    error.value = ''
  }

  function clearJobs() {
    recommendations.value = []
    selectedJob.value = undefined
    preparation.value = undefined
    question.value = answer.value = ''
  }

  function restartNeeds() {
    if (pending.value) return
    const { grade, education } = student.value
    student.value = { ...empty, ...persistent(student.value), grade, education }
    invalidate()
  }

  function invalidate() {
    answers.value = []
    clearJobs()
    review.value = undefined
    directions.value = []
    selectedDirections.value = []
  }

  function save(value: Student, timetable: string, until: string, remember: boolean) {
    if (pending.value) return
    value = { ...value, school: value.school.trim(), major: value.major.trim() }
    if (!value.school || !value.major) {
      error.value = '请填写所在大学和专业。'
      return false
    }
    if (remember) {
      const record = { ...persistent(value), timetable, until: timetable ? until : '' }
      try {
        localStorage.setItem(storageKey, JSON.stringify(record))
        saved.value = record
      } catch {
        error.value = '浏览器无法保存资料，请选择仅本次使用。'
        return false
      }
    }
    if (JSON.stringify(value) !== JSON.stringify(student.value) || files.value.length) invalidate()
    student.value = value
    go(2)
    return true
  }

  function revise(value: Student) {
    if (!save(value, '', '', false)) return false
    invalidate()
    const summary = [value.major, value.city, value.goal, value.availability].filter(Boolean).join(' · ')
    review.value = { profile: { ...student.value, summary }, ready: true, question: null }
    return true
  }

  function reset(clear = false) {
    if (pending.value) return
    if (clear) localStorage.removeItem(storageKey)
    saved.value = readSaved()
    student.value = restored()
    invalidate()
    files.value = []
    answers.value = []
    go(furthest.value)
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



  function analyze(responses: string[], followup = false) {
    const previous = review.value
    if (followup && previous && !responses.length) {
      review.value = { ...previous, ready: true, question: null }
      return
    }
    const history: Turn[] = []
    if (followup && previous?.question) history.push({role:'assistant', content: previous.question})
    return run('正在分析求职需求…', async () => {
      const parts = [...responses]
      for (const [i, file] of files.value.entries()) {
        pending.value = '正在读取附件 ' + (i + 1) + '/' + files.value.length + '…'
        try {
          parts.push('【上传资料】\n' + await api.upload(file))
        } catch (e) {
          throw new Error(file.name + '：' + (e instanceof Error ? e.message : '读取失败'))
        }
      }
      const content = parts.filter(Boolean).join('\n') || '按当前资料分析，未填写的信息保持未知。'
      if (content.length > 12000) throw new Error('附件和消息合计超过 12000 字，请拆分后发送。')
      pending.value = '正在分析你的资料…'
      const reply = await api.chat(student.value, history, content)

      const combined = followup ? [...answers.value, ...responses] : responses
      files.value = []
      invalidate()
      answers.value = combined
      const { school, major } = student.value
      student.value = { ...reply.student, school, major }
      review.value = { ...reply.result, profile: { ...reply.result.profile, school, major },
        ready: followup || reply.result.ready || !reply.result.question }
    })
  }

  function confirmProfile() {
    const result = review.value
    if (!result?.ready || files.value.length) return
    if (directions.value.length) return go(3)
    return run('正在生成职业方向…', async () => {
      directions.value = await api.directions(result.profile)
      step.value = 3
    })
  }

  function search(names: string[]) {
    const profile = review.value?.profile
    if (!profile || !names.length || names.length > 5) return
    const keywords = Object.fromEntries(directions.value.filter(d => names.includes(d.name))
      .map(d => [d.name, d.keywords.filter(k => k.trim())]))
    return run('正在检索校招宝并分析匹配程度…', async () => {
      const jobs = await api.recommend({ profile, directions: names, keywords })
      clearJobs()
      selectedDirections.value = names
      if (!jobs.length) throw new Error('没有匹配的岗位，请换个方向或返回修改求职需求。')
      recommendations.value = jobs
      step.value = 4
    })
  }

  function confirmPlace(job: Recommendation, index: number) {
    const profile = review.value?.profile
    if (!profile || !recommendations.value.includes(job)) return
    return run('正在重新核对通勤…', async () => {
      const updated = await api.confirmPlace({ profile, job }, index)
      recommendations.value.splice(recommendations.value.indexOf(job), 1, updated)
      if (selectedJob.value === job) {
        selectedJob.value = undefined
        preparation.value = undefined
      }
    })
  }

  function prepare(job: Recommendation) {
    const profile = review.value?.profile
    if (!profile || !recommendations.value.includes(job)) return
    return run('正在整理面试与学习建议…', async () => {
      preparation.value = await api.prepare({ profile, job })
      selectedJob.value = job
      step.value = 5
    })
  }

  function ask(job: Recommendation, text: string) {
    const profile = review.value?.profile
    if (!profile || !text.trim() || !recommendations.value.includes(job)) return
    return run('正在核对岗位信息…', async () => {
      answer.value = (await api.followup({profile,job}, text)).answer
      question.value = text
    })
  }

  function attach(incoming: File[]) {
    if (pending.value) return
    error.value = ''
    for (const file of incoming) {
      if (file.size > 8 * 1024 * 1024) {
        error.value = file.name + ' 超过 8 MB，未添加。'
      } else {
        files.value = [...files.value, file]
      }
    }
  }

  function removeFile(index: number) {
    if (pending.value) return
    files.value = files.value.filter((_, i) => i !== index)
    error.value = ''
  }


  return { step, furthest, go, student, saved, pending, error, files, attach, removeFile, review,
    directions, selectedDirections, recommendations, selectedJob, preparation, answers, question, answer,
    revise, save, reset, analyze, confirmProfile, search, confirmPlace, prepare, ask, restartNeeds }
}
