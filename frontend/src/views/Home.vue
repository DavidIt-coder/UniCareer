<script setup lang="ts">
import { computed, nextTick, onMounted, shallowRef, useTemplateRef, watch } from 'vue'
import { Button, Drawer, Input, Modal } from 'ant-design-vue'
import StudentForm from '../components/StudentForm.vue'
import DirectionPicker from '../components/DirectionPicker.vue'
import { today, useConsultation } from '../composables/useConsultation'
import type { Student } from '../types'

const { student, saved, messages, pending, error, draft, useModel, hasSaved,
  save, reset, send, search, prepare, upload } = useConsultation()
const editing = shallowRef(false)
const modelAvailable = shallowRef(false)
const picker = useTemplateRef<HTMLInputElement>('picker')
const thread = useTemplateRef<HTMLElement>('thread')
const kind = shallowRef('')
const identity = computed(() => [student.value.school, student.value.campus, student.value.major,
  student.value.experience].filter(Boolean).join(' · '))
const changed = computed(() => (['school','campus','major','experience'] as const)
  .some(k => student.value[k] !== saved.value[k]))
const prompts = ['我没做过项目，能找实习吗？', '想在暑假找兼职赚点钱', '我学过 Python，推荐几个方向']
onMounted(async () => {
  try { modelAvailable.value = (await (await fetch('/api/health')).json()).model_available }
  catch { error.value = '后端暂时不可用，请检查服务。' }
})
watch(() => messages.value.length, async () => {
  await nextTick()
  if (thread.value) thread.value.scrollTop = thread.value.scrollHeight
})
function pick(label: string) {
  kind.value = label
  picker.value?.click()
}
function selected() {
  const file = picker.value?.files?.[0]
  if (file) upload(file, kind.value)
  if (picker.value) picker.value.value = ''
}
function update(value: Student, timetable: string, until: string) {
  if (save(value, timetable, until)) editing.value = false
}
function startOver() {
  if (!changed.value && !draft.value) return reset()
  Modal.confirm({
    title: changed.value ? '有尚未确认的资料' : '还有未发送的草稿',
    content: '新咨询只保留已保存的资料。当前对话和草稿会清空。',
    cancelText: '先返回', okText: '开始新咨询',
    onOk: () => reset(),
  })
}
function forget() {
  Modal.confirm({ title: '清除本机资料和本次对话？', okText: '清除', cancelText: '取消',
    onOk: () => { reset(true); editing.value = false } })
}
function keydown(event: KeyboardEvent) {
  if (event.key === 'Enter' && !event.shiftKey && !event.isComposing) {
    event.preventDefault()
    send()
  }
}
</script>

<template>
  <header class="row">
    <strong><img src="/icon.svg" alt="" width="34" />职引 <span>UniCareer</span></strong>
    <div>
      <Button type="text" :disabled="!!pending" @click="editing = true">我的资料</Button>
      <Button type="text" :disabled="!!pending" @click="startOver">＋ 新咨询</Button>
    </div>
  </header>
  <main>
    <div class="row status">
      <small>{{ useModel ? '模型对话' : '本地引导 · 未调用模型' }} · 岗位为虚构示例</small>
      <label v-if="modelAvailable"><input v-model="useModel" type="checkbox" :disabled="!!pending" />使用模型</label>
    </div>
    <div v-if="identity || hasSaved" class="row memory">
      <span>{{ identity || '已保存课表' }}</span>
      <Button size="small" type="link" :disabled="!!pending" @click="editing = true">
        {{ changed ? '核对并记住' : '已保存 · 编辑' }}
      </Button>
    </div>
    <section ref="thread" class="thread" aria-label="咨询记录" aria-live="polite">
      <template v-if="!messages.length">
        <section class="banner">
          <h1>{{ hasSaved ? '这次想找什么工作？' : '聊聊你想找的工作' }}</h1>
          <p>{{ hasSaved ? '已带入你的资料，直接说这次的打算就好。' : '没有简历或项目也没关系，从兴趣和空闲时间聊起。' }}</p>
        </section>
        <div class="suggestions">
          <small>试试这样开场</small>
          <button v-for="item in prompts" :key="item" :disabled="!!pending" @click="draft = item">{{ item }}　↗</button>
        </div>
      </template>
      <div v-for="(item, i) in messages" :key="i" :class="['turn',item.role]">
        <b v-if="item.role === 'assistant'">职引</b>
        <p>{{ item.jobs ? item.content.split('\n')[0] : item.content }}</p>
        <DirectionPicker v-if="item.directions?.length && i === messages.length - 1"
          :items="item.directions" :pending="!!pending" @search="search" />
        <ul v-else-if="item.directions?.length">
          <li v-for="d in item.directions" :key="d.name">{{ d.name }} · {{ d.work }}</li>
        </ul>
        <article v-for="job in item.jobs" :key="job.id">
          <div class="row"><b>{{ job.title }}</b><small>{{ job.verdict }}</small></div>
          <p>{{ job.company }} · {{ job.city }} · 薪资{{ job.salary }}</p>
          <p>{{ job.reason }}</p>
          <Button type="link" size="small" :disabled="!!pending" @click="prepare(job)">了解投递准备</Button>
        </article>
        <Button v-if="i === messages.length - 1 && !item.jobs && !item.directions?.length"
          type="link" :disabled="!!pending || !!draft" @click="send('跳过这个问题，先推荐方向')">跳过，先看方向</Button>
      </div>
      <small v-if="pending" role="status">{{ pending }}</small>
    </section>
    <form class="composer" @submit.prevent="send()">
      <p v-if="error" role="alert">{{ error }}</p>
      <small v-if="draft.includes('【')">已提取到草稿，请核对文字、时间和隐私信息后再发送。</small>
      <Input.TextArea v-model:value="draft" :disabled="!!pending" :bordered="false" :auto-size="{minRows: 2, maxRows: 6}"
        aria-label="发送求职消息" placeholder="说说你的想法，或者先发一份简历、课程照片…" @keydown="keydown" />
      <input ref="picker" type="file" hidden accept=".pdf,.jpg,.jpeg,.png,.webp" @change="selected" />
      <div class="row">
        <div class="tools">
          <Button v-for="name in ['简历','历史课程','课表']" :key="name" :disabled="!!pending" @click="pick(name)">＋ {{ name }}</Button>
          <Button v-if="saved.timetable && saved.until >= today()" :disabled="!!pending"
            @click="draft += '【本学期课表】' + saved.timetable">用已存课表</Button>
        </div>
        <Button html-type="submit" type="primary" :loading="!!pending" :disabled="!draft.trim() || draft.length > 12000">发送 ↑</Button>
      </div>
    </form>
    <small class="notice">{{ draft.length > 12000 ? '内容超过 12000 字，请分次发送。' : useModel
      ? '发送时将把资料、本轮内容和近期对话交给配置的模型。'
      : 'PDF 或图片在本机提取文字，单份最多 8 MB。只有确认保存的资料会跨咨询保留。' }}</small>
  </main>
  <Drawer v-model:open="editing" title="我的资料" :width="460" destroy-on-close>
    <StudentForm :student="student" :timetable="saved.timetable" :until="saved.until" @save="update" @clear="forget" />
    <p v-if="error" role="alert">{{ error }}</p>
  </Drawer>
</template>
