<script setup lang="ts">
import { Button } from 'ant-design-vue'
import type { Recommendation, Preparation } from '../types'
defineProps<{ job: Recommendation; preparation: Preparation; active: boolean; pending: boolean }>()
defineEmits<{ ask: [] }>()
const fields = { interview: '面试重点', learning: '学习方向', resume: '简历建议' } as const
</script>

<template>
  <article>
    <h2>{{ job.title }} · {{ job.company }}</h2>
    <p v-if="preparation.strengths.length">已有优势　{{ preparation.strengths.join('、') }}</p>
    <p v-if="preparation.gaps.length">能力差距　{{ preparation.gaps.join('、') }}</p>
    <section v-for="(label,key) in fields" :key="key">
      <h3>{{ label }}</h3><p>{{ preparation[key] }}</p>
    </section>
    <Button v-if="active" :disabled="pending" @click="$emit('ask')">针对该岗位继续提问</Button>
  </article>
</template>
