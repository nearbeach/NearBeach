<script setup lang="ts">
import {computed} from "vue";
import {WlkModalHeader, WlkModal, WlkModalFooter, WlkButton} from "whelk-ui";

// Define model
const model = defineModel<boolean>();

// Define computed
const modalClass = computed(() => {
	return model.value ? "open" : "";
});

// Define functions
function closeModal() {
	model.value = false;
}
</script>

<template>
	<WlkModal :class="modalClass">
		<WlkModalHeader>
			<div class="modal-header-row">
				<h3>Edit Kanban Card</h3>
			</div>
		</WlkModalHeader>
		Edit a kanban card
		<WlkModalFooter class="wlk-modal-footer">
			<WlkButton class="danger compact" @click="closeModal">Close</WlkButton>
			<WlkButton class="success compact" @click="closeModal">Save</WlkButton>
		</WlkModalFooter>
	</WlkModal>
</template>

<style scoped>
.wlk-modal-footer {
	display: flex;
	justify-content: space-between;
	padding-top: 1rem;
}
</style>