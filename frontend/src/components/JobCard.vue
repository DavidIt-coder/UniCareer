<script setup lang="ts">
import { Button } from 'ant-design-vue'
import CommuteMap from './CommuteMap.vue'
import type { Recommendation } from '../types'
defineProps<{ job: Recommendation; active: boolean; pending: boolean }>()
defineEmits<{ ask: []; prepare: []; place: [index: number] }>()
const matches = { strengths: '已有优势', gaps: '能力差距', conflicts: '硬性冲突', unknowns: '待确认事项' } as const
const labels = { salary: '薪资', attendance: '出勤', address: '地址' }
const web = (url: string | null) => url && /^https?:\/\//i.test(url) ? url : undefined
</script>

<template>
  <article>
    <div class="row">
      <h2>{{ job.title }}</h2>
      <b :data-level="job.verdict">{{ job.verdict }}</b>
    </div>
    <p>{{ job.company }} · {{ job.city || '城市未公开' }} · {{ job.work_mode }}</p>
    <p>薪资　{{ job.salary }}　每周到岗　{{ job.attendance || '未公开' }}</p>
    <p>办公地点　{{ job.address || '未公开' }}</p>
    <CommuteMap :commute="job.commute" :online="job.work_mode === '线上'" />
    <div v-if="active && job.places.length > 1">
      <p>请选择已核实的办公地点，不确定时可跳过。</p>
      <Button v-for="(place, index) in job.places" :key="index" :disabled="pending"
        class="place" @click="$emit('place', index)">{{ place.name }} · {{ place.address }}</Button>
    </div>
    <h3>推荐理由</h3><p>{{ job.reason }}</p>
    <template v-for="(label,key) in matches" :key="key">
      <p v-if="job[key].length" :class="key"><b>{{ label }}　</b>{{ job[key].join('、') }}</p>
    </template>
    <details>
      <summary>岗位要求与招聘信息</summary>
      <p>批次 {{ job.batch || '未公开' }} · 毕业年份 {{ job.grad_year || '未公开' }}</p>
      <p>发布 {{ job.publish_date || '未公开' }} · 截止 {{ job.deadline || '未公开' }}</p>
      <p>{{ job.requirement }}</p>
      <p v-if="job.jd && job.jd !== job.requirement">{{ job.jd }}</p>
    </details>
    <p v-for="entry in job.evidence" :key="entry.field + entry.url">
      Tavily 补查 · {{ labels[entry.field] }}　<a :href="web(entry.url)" target="_blank" rel="noopener noreferrer">{{ entry.title }} · {{ entry.value }} ↗</a>
    </p>
    <small>数据来源：校招宝 · 查询时间 {{ job.queried_at || '未知' }}</small>
    <div class="actions">
      <a v-if="web(job.source_url)" :href="web(job.source_url)" target="_blank" rel="noopener noreferrer">招聘原文 ↗</a>
      <template v-if="active">
        <Button :disabled="pending" @click="$emit('ask')">继续追问</Button>
        <Button type="primary" :disabled="pending" @click="$emit('prepare')">求职准备</Button>
      </template>
      <small v-else>历史结果</small>
    </div>
  </article>
</template>

<style scoped>
h2 { margin: 0 }
[data-level] { flex: none; color: #146552; background: #dcefe4; border-radius: 10px; padding: 3px 8px; font-size: 13px }
[data-level="可以考虑"] { background: #e3edf8; color: #31587f }
[data-level="待确认"], p.unknowns { color: #80510c; background: #fff3d6 }
[data-level="暂不推荐"], p.conflicts { color: #99351e; background: #ffebe5 }
.place { white-space: normal; height: auto; max-width: 100%; margin-bottom: 4px }
</style>
