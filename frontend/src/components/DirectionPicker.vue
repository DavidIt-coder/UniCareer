<script setup lang="ts">
import { computed, ref, shallowRef } from 'vue'
import QuestionRound from './QuestionRound.vue'
import { Button, Input } from 'ant-design-vue'
import type { Direction } from '../types'

const props = defineProps<{ items: Direction[]; initial: string[]; pending: boolean }>()
defineEmits<{ search: [names: string[]] }>()
const selected = ref(props.initial.filter(name => props.items.some(d => d.name === name)))
const custom = shallowRef(props.initial.find(name => !selected.value.includes(name)) || '')
const guided = ref(false)
function chooseGuided([value]: string[]) {
  if (value) {
    if (props.items.some(d => d.name === value)) {
      selected.value = [value]
      custom.value = ''
    } else {
      selected.value = []
      custom.value = value
    }
  }
  guided.value = false
}
// 泛化请求沿用已选方向。未勾选时明示采用首个建议。
const general = computed(() => /^(?:帮我|给我)?(?:找|推荐|搜|选)?(?:点|些|一些|几个|一下)?(?:相关|类似|合适|适合我|和专业相关|差不多|都行|都可以|随便|不限)(?:的)?(?:职位|岗位|工作|实习)?(?:就行了?|就可以了?|吧)?[。！!]*$/.test(custom.value.trim()))
const names = computed(() => {
  if (general.value) return selected.value.length ? [...selected.value] : props.items.slice(0, 1).map(d => d.name)
  return [...new Set([...selected.value, custom.value.trim()].filter(Boolean))]
})
</script>

<template>

  <Button type="link" :disabled="pending" @click="guided = !guided">{{ guided ? '收起问题' : '快速选择一个方向' }}</Button>
  <QuestionRound v-if="guided" :items="[{ title: '最想先尝试哪个方向？', options: items.map(d => d.name) }]"
    :pending="pending" submit-label="选定方向" @submit="chooseGuided" />
  <template v-else>
  <label v-for="item in items" :key="item.name" class="choice">
    <input v-model="selected" type="checkbox" :value="item.name" :disabled="pending" />
    <span><b>{{ item.name }}</b><br />{{ item.reason }}<br />工作内容　{{ item.work }}<br /><small>能力差距　{{ item.gap }}</small></span>
  </label>
  <Input v-model:value="custom" :disabled="pending" placeholder="也可以填写其他方向" :maxlength="100" />
  <p v-if="general">将按「{{ names.join('、') }}」搜索，可勾选其他方向。</p>
  <div class="actions">
    <small>已选 {{ names.length }} 个方向，最多 5 个</small>
    <Button type="primary" :disabled="pending || !names.length || names.length > 5"
      @click="$emit('search', names)">搜索真实岗位　→</Button>
  </div>
  </template>
</template>
