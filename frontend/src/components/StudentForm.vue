<script setup lang="ts">
import { Button, Input } from 'ant-design-vue'
import { reactive, shallowRef } from 'vue'
import type { Student } from '../types'
import { today } from '../composables/useConsultation'

const props = defineProps<{ student: Student; timetable: string; until: string }>()
defineEmits<{ save: [student: Student, timetable: string, until: string]; clear: [] }>()
const form = reactive({ ...props.student })
const timetable = shallowRef(props.timetable)
const until = shallowRef(props.until)
const fields = { school: '学校', campus: '校区', major: '专业' } as const
const temporary = { city: '求职城市', availability: '可用时间', goal: '求职目标', preference: '偏好' } as const
</script>

<template>
  <form @submit.prevent="$emit('save', { ...form }, timetable.trim(), until)">
    <p>全部选填。确认后保存在此浏览器，新咨询会复用基本资料。请勿填写联系方式。</p>
    <div class="grid">
      <label v-for="(name, key) in fields" :key="key">{{ name }}
        <Input v-model:value="form[key]" :maxlength="100" />
      </label>
    </div>
    <label>已修课程、技能或经历
      <Input.TextArea v-model:value="form.experience" :rows="3" :maxlength="4000" />
    </label>
    <label>本学期课表摘要（新咨询需手动选用）
      <Input.TextArea v-model:value="timetable" :rows="2" :maxlength="2000" placeholder="例如周二、周四全天无课" />
    </label>
    <label v-if="timetable.trim()">课表有效至
      <input v-model="until" type="date" :min="today()" required />
    </label>
    <details>
      <summary>仅本次使用的条件</summary>
      <div class="grid">
        <label v-for="(name, key) in temporary" :key="key">{{ name }}
          <Input v-model:value="form[key]" :maxlength="500" />
        </label>
      </div>
    </details>
    <div class="actions">
      <Button danger @click="$emit('clear')">清除本机资料</Button>
      <Button type="primary" html-type="submit">确认并保存</Button>
    </div>
  </form>
</template>

<style scoped>
label, details { margin: 12px 0 }
summary { cursor: pointer; color: #11695d }
</style>
