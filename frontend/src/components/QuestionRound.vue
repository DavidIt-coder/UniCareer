<script setup lang="ts">
import { computed, ref } from 'vue'
import { Button, Input } from 'ant-design-vue'
const props = defineProps<{
  items: { title: string; options: string[]; multiple?: boolean }[]
  pending: boolean
  submitLabel: string
  first?: number
}>()
const emit = defineEmits<{ submit: [values: string[]] }>()
const index = ref(0)
const results = ref(props.items.map(() => ({ choices: [] as string[], custom: '' })))
const current = computed(() => props.items[index.value])
const result = computed(() => results.value[index.value])
function choose(option: string) {
  const list = result.value.choices
  if (list.includes(option)) list.splice(list.indexOf(option),1)
  else if (current.value.multiple) list.push(option)
  else {
    result.value.choices = [option]
    result.value.custom = ''
  }
}
function next(skip = false) {
  if (props.pending) return
  if (skip) results.value[index.value] = { choices: [], custom: '' }
  if (index.value < props.items.length - 1) index.value++
  else emit('submit', results.value.map(v => [...v.choices, v.custom.trim()].filter(Boolean).join('、')))
}
</script>

<template>
  <section class="round">
    <div class="row"><b>引导问题</b><small>第 {{ index + 1 }} 题，共 {{ items.length }} 题</small></div>
    <h2 aria-live="polite">Q{{ (first || 1) + index }}　{{ current.title }}</h2>
    <p v-if="current.multiple">可多选，首选目标请第一个选。</p>
    <button v-for="(option,i) in current.options" :key="option" class="option" :disabled="pending"
      :aria-pressed="result.choices.includes(option)" @click="choose(option)">
      <span>{{ i + 1 }}</span>{{ option }}
      <b v-if="result.choices.includes(option)">{{ current.multiple && result.choices[0] === option ? '首选' : '✓' }}</b>
    </button>
    <Input v-model:value="result.custom" :disabled="pending" placeholder="或自行填写回复" :maxlength="500"
      @input="!current.multiple && (result.choices = [])" />
    <div class="actions">
      <Button :disabled="pending || !index" @click="index--">上一步</Button>
      <Button :disabled="pending" type="text" class="skip" @click="next(true)">跳过</Button>
      <Button type="primary" :disabled="pending || (!result.custom.trim() && !result.choices.length)" @click="next()">
        {{ index === items.length - 1 ? submitLabel : '下一步' }}
      </Button>
    </div>
  </section>
</template>

<style scoped>
.round { margin-top: 18px }
.round h2 { margin: 18px 0 }
.option { display: flex; align-items: center; text-align: left; width: 100%; border: 1px solid #dce6e1; border-radius: 10px; margin: 10px 0; gap: 14px; padding: 12px 16px; font-size: 15px }
.option span { background: #eef3f1; border-radius: 6px; padding: 1px 9px }
.option:hover, .option[aria-pressed=true] { border-color: #15826d; background: #edf9f2 }
.option[aria-pressed=true] span { color: white; background: #11695d }
.option b, .skip { margin-left: auto; color: #11695d }
</style>
