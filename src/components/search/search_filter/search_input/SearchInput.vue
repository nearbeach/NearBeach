<script setup lang="ts">
import { Search } from '@lucide/vue';

// Define props
defineProps({
	placeholder: {
		type: String,
		required: false,
		default: "",
	},
});

// Define Model
const model = defineModel({
	type: String,
	required: true,
})
</script>

<template>
    <div class="search-input">
        <Search />
        <input
			type="search"
			:placeholder="placeholder"
			v-model="model"
		/>
    </div>
</template>

<style scoped>
.search-input {
    input {
        width: 100%;
        padding: 0.5rem 0.5rem 0.5rem 2.25rem;
    }

    svg {
        width: 1.5rem;
        height: 1.5rem;
        position: absolute;
        transform: translateY(0.75rem) translateX(0.5rem);
        color: var(--text-red);
    }
}
</style>
