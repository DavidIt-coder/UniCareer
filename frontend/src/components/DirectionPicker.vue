<script setup lang="ts">
import { computed, ref, shallowRef } from 'vue'
import { Button, Input } from 'ant-design-vue'
import type { Direction } from '../types'

defineProps<{ items: Direction[]; pending: boolean }>()
defineEmits<{ search: [names: string[]] }>()
const selected = ref<string[]>([])
const custom = shallowRef('')
const names = computed(() => [...new Set([...selected.value, custom.value.trim()].filter(Boolean))])
</script>

<template>
  <h2>选择职业方向</h2>
  <label v-for="item in items" :key="item.name" class="choice">
    <input v-model="selected" type="checkbox" :value="item.name" :disabled="pending" />
    <span><b>{{ item.name }}</b> · {{ item.work }}<br /><small>{{ item.gap }}</small></span>
  </label>
  <Input v-model:value="custom" :disabled="pending" placeholder="也可以填写其他方向" :maxlength="100" />
  <div class="actions">
    <small>已选 {{ names.length }} 个方向</small>
    <Button type="primary" :loading="pending" :disabled="!names.length || names.length > 5"
      @click="$emit('search', names)">查看示例岗位　→</Button>
  </div>
</template>
