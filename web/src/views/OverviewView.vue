<script setup lang="ts">
import { formatAmount } from "../lib/format";

const sampleCost = 1140;
</script>

<template>
  <main>
    <h1>词条台账</h1>
    <p>骨架页：{{ formatAmount(sampleCost) }} 体力</p>
  </main>
</template>
