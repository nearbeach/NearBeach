<script setup lang="ts">
import {computed} from "vue";
import {WlkModalHeader, WlkModal, WlkModalFooter, WlkButton} from "whelk-ui";

// Define props
const props = defineProps({
	showModal: {
		type: Boolean,
		required: true,
	},
});

// Define computed
const modalClass = computed(() => {
	return props.showModal ? "wlk-modal open" : "wlk-modal";

});
</script>

<template>
	<WlkModal :class="modalClass">
		<WlkModalHeader>
			<div class="modal-header-row">
				<h3>New Kanban Card</h3>
			</div>
		</WlkModalHeader>
		Creating a new card
		<WlkModalFooter>
			<WlkButton>Why am I in pain?</WlkButton>
		</WlkModalFooter>
	</WlkModal>
</template>
