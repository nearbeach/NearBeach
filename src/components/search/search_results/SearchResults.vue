<script setup lang="ts">
import SearchCard from '@/components/search/search_results/search_card/SearchCard.vue';
import SearchHeader from '@/components/search/search_results/search_header/SearchHeader.vue';
import {WlkCard} from "whelk-ui";
import {useSearchStore} from "@/stores/search/search.ts";
import {useRoute} from "vue-router";
import {computed} from "vue";
import {rfcHigherOrderStatus} from "@/utils/rfc.ts";
import type {StatusInterface} from "@/utils/interfaces/stores/StatusInterface.ts";

// Define route
const route = useRoute();

// Define stores
const store = useSearchStore();

// Define computed
const destination = computed(() => {
	return `${route.meta.destination}`;
});

// Most objects have a status with a higher order status. A request for change has a fixed list - {value, label}
type SearchStatus = Partial<StatusInterface> & { value?: number, label?: string };

function statusLabel(status: SearchStatus | undefined): string {
	return status?.label ?? status?.status ?? "";
}

function higherOrder(status: SearchStatus | undefined): string {
	if (status?.value !== undefined) {
		return rfcHigherOrderStatus(status.value);
	}
	return status?.higher_order_status?.value ?? "";
}
</script>

<template>
    <WlkCard class="search-results">
        <SearchHeader />
        <SearchCard
			v-for="item in store.searchResults"
			:id="item.id"
			:key="item.id"
			:higher-order-status="higherOrder(item.status)"
			:object-type="destination"
			:status="statusLabel(item.status)"
			:title="item.title"
		/>
    </WlkCard>
</template>

<style scoped>
.search-results {
	@media (--medium-screen) {
		margin: 0 0.5rem;
	}
}
</style>
