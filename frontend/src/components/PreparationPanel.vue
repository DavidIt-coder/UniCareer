<script setup lang="ts">
import { shallowRef, watch } from 'vue'
import { Button, Input } from 'ant-design-vue'
import type { Preparation, Recommendation } from '../types'

const props = defineProps<{
  job: Recommendation
  prep: Preparation
  pending: boolean
  messages: { question: string; answer: string }[]
}>()
defineEmits<{ ask: [question: string] }>()
const question = shallowRef('')
watch(() => props.messages.length, () => { question.value = '' })
</script>

<template>
  <h2>{{ job.title }} · 求职准备</h2>
  <article>
    <b>面试重点</b><p>{{ prep.interview }}</p>
    <b>学习方向</b><p>{{ prep.learning }}</p>
    <b>简历建议</b><p>{{ prep.resume }}</p>
  </article>
  <article v-for="(item, i) in messages" :key="i">
    <b>{{ item.question }}</b><p>{{ item.answer }}</p>
  </article>
  <form class="row" @submit.prevent="question.trim() && $emit('ask', question.trim())">
    <Input v-model:value="question" aria-label="岗位追问" :disabled="pending" :maxlength="500"
      placeholder="试试追问（演示仅回显岗位信息）" />
    <Button type="primary" html-type="submit" :disabled="!question.trim()" :loading="pending">发送</Button>
  </form>
</template>
