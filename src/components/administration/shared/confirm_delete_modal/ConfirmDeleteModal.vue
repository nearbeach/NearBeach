<script setup lang="ts">
import {WlkButton, WlkModal, WlkModalFooter, WlkModalHeader} from "whelk-ui";
import {useI18n} from "petite-vue-i18n";

// Define i18n
const {t} = useI18n();

// Define props and emits
defineProps<{
	title: string,
	message: string,
	isDeleting: boolean,
}>();
defineEmits<{
	cancel: [],
	confirm: [],
}>();
</script>

<template>
	<!-- WlkModal stays hidden until it has the "open" class - the parent decides when to render this -->
	<WlkModal class="confirm-delete-modal open">
		<WlkModalHeader>{{ title }}</WlkModalHeader>
		<p>{{ message }}</p>
		<WlkModalFooter>
			<WlkButton class="cancel-delete" v-on:click="$emit('cancel')">
				{{ t("confirm_delete_modal.cancel") }}
			</WlkButton>
			<WlkButton class="danger confirm-delete" :is-action-running="isDeleting" v-on:click="$emit('confirm')">
				<template v-slot:default>{{ t("confirm_delete_modal.delete") }}</template>
				<template v-slot:action-state>{{ t("confirm_delete_modal.deleting") }}</template>
			</WlkButton>
		</WlkModalFooter>
	</WlkModal>
</template>
