<script setup lang="ts">
import {useI18n} from "petite-vue-i18n";

// Define i18n
const {t} = useI18n();

</script>

<template>
    <h1>{{ t('request_for_change.title') }}</h1>
    <p>{{ t('request_for_change.todo') }}</p>
</template>

<style scoped>

</style>