<script setup lang="ts">
import { computed } from 'vue'
import type { Commute, Location } from '../types'
const props = defineProps<{ commute: Commute | null; online: boolean }>()
function point(location: Location, name: string) {
  return [location.longitude, location.latitude, encodeURIComponent(name)].join(',')
}
const navigation = computed(() => {
  const c = props.commute
  if (!c?.origin_location || !c.destination_location) return
  return 'https://uri.amap.com/navigation?from=' + point(c.origin_location, c.origin)
    + '&to=' + point(c.destination_location, c.destination)
    + '&mode=bus&src=UniCareer&coordinate=gaode&callnative=0'
})
</script>

<template>
  <p v-if="online">纯线上，无需通勤</p>
  <details v-else-if="commute">
    <summary>通勤详情 · {{ commute.transport }} · {{ commute.duration_minutes == null ? '耗时未知' : Math.ceil(commute.duration_minutes) + ' 分钟' }} · 地址{{ commute.address_status }}</summary>
    <p>{{ commute.origin || '起点待确认' }} → {{ commute.destination || '终点待确认' }}</p>
    <p>{{ commute.distance_km == null ? '距离未知' : '约 ' + commute.distance_km.toFixed(1) + ' 公里' }}</p>
    <p v-if="commute.address_status !== '明确'">请先核实实际办公地点，通勤估算仅供参考。</p>
    <a v-if="navigation" :href="navigation" target="_blank" rel="noopener noreferrer">在高德查看公交路线 ↗</a>
  </details>
  <p v-else>通勤未知，请核实工作方式和起终点。</p>
</template>
