<script setup lang="ts">
import { ConfigProvider } from 'ant-design-vue'
import Home from './views/Home.vue'
</script>

<template>
  <ConfigProvider :theme="{ token: { colorPrimary: '#11695d', borderRadius: 9, controlHeight: 42 } }">
    <Home />
  </ConfigProvider>
</template>
