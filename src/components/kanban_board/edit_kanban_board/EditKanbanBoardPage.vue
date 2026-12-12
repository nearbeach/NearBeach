<script setup lang="ts">
import {onMounted} from "vue";
import {loadObjectData} from "@/composables/loadObjectData.ts";
import KanbanBoardDetails
    from "@/components/kanban_board/edit_kanban_board/kanban_board_details/KanbanBoardDetails.vue";
import {AccessComponent} from "@/components/object_components/access";
import {PublicLinks} from "@/components/object_components/public_links";
import {WlkCard} from "whelk-ui";

// Define on mounted
onMounted(async () => {
	await loadObjectData();
});
</script>

<template>
	<div class="edit-kanban-board-page">
        <div class="container">
            <KanbanBoardDetails />

            <AccessComponent />

            <WlkCard class="public-links">
                <PublicLinks />
            </WlkCard>
        </div>
	</div>
</template>

<style scoped>
.edit-kanban-board-page {
    display: flex;
    justify-content: center;
    align-items: center;
    flex-direction: column;

    @media (--medium-screen) {
		margin: 0 0.5rem;
	}

    > .container {
        max-width: calc(var(--x-large-card-width));

        @media (--large-screen) {
			width: 100%;
			max-width: var(--large-grid-width);
			margin-right: 0.25rem;
		}

        > .access-component,
        > .public-links {
            padding: 0 0.5rem;
            margin-top: 1rem;

            @media (--medium-screen) {
                padding: 0.5rem 1rem;
            }

            @media (--large-screen) {
                padding: 0.5rem 1rem;
            }
        }
    }
}
</style>
