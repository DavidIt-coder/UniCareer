<script setup lang="ts">
import { Button, Input } from 'ant-design-vue'
import { reactive, shallowRef } from 'vue'
import type { Student } from '../types'
import { today } from '../composables/useConsultation'

const props = defineProps<{ student: Student; timetable: string; until: string; sessionOnly: boolean; pending: boolean; canClear?: boolean }>()
const emit = defineEmits<{ save: [student: Student, timetable: string, until: string, remember: boolean]; clear: [] }>()
const form = reactive<Student>(JSON.parse(JSON.stringify(props.student)))
const timetable = shallowRef(props.timetable)
const until = shallowRef(props.until)
const remember = shallowRef(false)
const fields = { school: ['所在大学','例如 华东师范大学'], major: ['所学专业','例如 软件工程'], campus: ['校区','例如 中山北路校区'] } as const
const temporary = { city: '求职城市', commute_origin: '通勤起点',
  availability: '可用时间', goal: '求职目标', preference: '偏好' } as const
const lists = { hard_conditions: '必须满足', soft_preferences: '尽量满足' } as const
const lines = reactive({ courses: form.courses.join('\n'), hard_conditions: form.hard_conditions.join('\n'),
  soft_preferences: form.soft_preferences.join('\n') })
function submit() {
  for (const key of Object.keys(lines) as (keyof typeof lines)[]) {
    form[key] = lines[key].split('\n').map(v => v.trim()).filter(Boolean)
  }
  emit('save', { ...form, skills: form.skills.filter(s => s.name.trim()).map(s => ({ ...s })) }, timetable.value.trim(), until.value, remember.value)
}
</script>

<template>
  <form @submit.prevent="submit">
    <fieldset :disabled="pending">
    <div class="grid basics">
      <label v-for="([name, hint], key) in fields" :key="key">
        <span>{{ name }} <em v-if="key !== 'campus'">*</em></span>
        <Input v-model:value="form[key]" :required="key !== 'campus'" :placeholder="hint" :maxlength="100" />
      </label>
      <label>年级
        <select v-model="form.grade">
          <option value="">选择年级</option>
          <option v-for="v in ['大一','大二','大三','大四','大五','研一','研二','研三','已毕业','其他']" :key="v">{{ v }}</option>
        </select>
      </label>
    </div>
    <div class="degree">
      <span>学历</span>
      <button v-for="v in ['专科','本科','硕士','博士']" :key="v" type="button"
        :aria-pressed="form.education === v" @click="form.education = form.education === v ? '' : v">{{ v }}</button>
    </div>
    <slot />
    <details :open="sessionOnly">
    <summary>课程、技能与经历 <small>选填</small></summary>
    <label>已修课程（每行一项）<Input.TextArea v-model:value="lines.courses" /></label>
    <div v-for="(skill,i) in form.skills" :key="i" class="tools">
      <Input v-model:value="skill.name" aria-label="技能名称" style="width: 45%" />
      <select v-model="skill.level" aria-label="技能水平">
        <option>学过</option><option>使用过</option><option>待确认</option>
      </select>
      <Button type="text" @click="form.skills.splice(i,1)">移除</Button>
      <Input v-model:value="skill.evidence" placeholder="支撑经历（可选）" />
    </div>
    <Button @click="form.skills.push({ name: '', level: '待确认', evidence: '' })">＋ 添加技能</Button>
    <label>个人经历<Input.TextArea v-model:value="form.experience" :rows="3" :maxlength="4000" /></label>
    </details>
    <details v-if="!sessionOnly"><summary>课表与有效期 <small>选填</small></summary>
      <label>本学期课表摘要（新咨询需手动选用）
        <Input.TextArea v-model:value="timetable" :rows="2" :maxlength="2000" placeholder="例如周二、周四全天无课" />
      </label>
      <label v-if="timetable.trim()">课表有效至<input v-model="until" type="date" :min="today()" required /></label>
    </details>
    <details v-if="sessionOnly" open>
      <summary>仅本次使用的条件</summary>
      <div class="grid">
        <label v-for="(name, key) in temporary" :key="key">{{ name }}
          <Input v-model:value="form[key]" :maxlength="500" />
        </label>
      </div>
      <label v-for="(name,key) in lists" :key="key">{{ name }}（每行一项）
        <Input.TextArea v-model:value="lines[key]" />
      </label>
    </details>
    <div class="actions">
      <Button v-if="canClear && !sessionOnly" type="text" danger @click="$emit('clear')">清除资料</Button>
      <Button v-if="!sessionOnly" html-type="submit" @click="remember = false">仅本次使用</Button>
      <Button type="primary" html-type="submit" :disabled="pending" @click="remember = !sessionOnly">
        {{ sessionOnly ? '更新本次画像' : '保存到本机并继续' }}
      </Button>
    </div>
    </fieldset>
  </form>
</template>

<style scoped>
fieldset { border: 0; margin: 0; padding: 0; min-width: 0 }
details label, .tools { margin: 12px 0 }
em { color: #cf503b; font-style: normal }
.degree { display: flex; align-items: center; gap: 10px; margin: 22px 0; font-weight: 600 }
.degree span { margin-right: 8px }
.degree button { flex: 1; padding: 8px 0; border: 1px solid #d9e0dd; border-radius: 8px; color: #536360; font-weight: 400 }
.degree button[aria-pressed=true], .degree button:hover { background: #e6f6ef; color: #11695d; border-color: #178371 }
details { padding: 14px 0; border-bottom: 1px solid #e6ece9 }
summary small { margin-left: 6px }
.actions { justify-content: flex-end; border: none; padding: 0 }
</style>
