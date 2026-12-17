<script setup lang="ts">
import { Button } from 'ant-design-vue'
import type { Profile } from '../types'
defineProps<{ profile: Profile; pending: boolean; hasDraft: boolean; ready: boolean }>()
defineEmits<{ edit: []; confirm: [] }>()
const fields = { school: '学校', campus: '校区', major: '专业', grade: '年级', education: '学历',
  city: '求职城市', commute_origin: '通勤起点', availability: '可用时间' } as const
</script>

<template>
  <article>
    <h2>请确认你的求职画像</h2>
    <p v-if="!ready">{{ profile.summary }}</p>
    <div class="grid">
      <div v-for="(label,key) in fields" :key="key">
        <small>{{ label }}　</small>{{ profile[key] || '未填写' }}
      </div>
    </div>
    <h3>能力与经历</h3>
    <p v-if="profile.courses.length">课程　{{ profile.courses.join('、') }}</p>
    <p v-for="skill in profile.skills" :key="skill.name">
      <b>{{ skill.name }} · {{ skill.level }}</b>　{{ skill.evidence }}
    </p>
    <p>{{ profile.experience || '暂未补充经历，可以跳过' }}</p>
    <h3>求职目标</h3>
    <p>{{ profile.goal || '待补充' }}</p>
    <p v-if="profile.preference">{{ profile.preference }}</p>
    <p><b>必须满足　</b>{{ profile.hard_conditions.join('、') || '未设置' }}</p>
    <p><b>尽量满足　</b>{{ profile.soft_preferences.join('、') || '未设置' }}</p>
    <div class="actions">
      <Button :disabled="pending" @click="$emit('edit')">修改画像</Button>
      <Button type="primary" :disabled="pending || hasDraft" @click="$emit('confirm')">
        {{ ready ? '确认画像，探索方向' : '跳过追问并确认画像' }}
      </Button>
    </div>
    <small>{{ hasDraft ? '请先发送或清空草稿。' : '确认仅用于本次咨询，需要跨咨询复用时请在「基础资料」中保存。' }}</small>
  </article>
</template>
