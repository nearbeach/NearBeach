<script setup lang="ts">
import {onMounted, ref} from "vue";
import {useObjectStore} from "@/stores/object/object.ts";
import {safeFetch} from "@/composables/safeFetch.ts";
import {getCsrfToken} from "@/composables/getCsrfToken.ts";
import {useErrorStore} from "@/stores/error/error.ts";
import shortObjectDictionary from "@/utils/dictionary/ShortObjectDictionary.ts";
import type {ResponseInterface} from "@/utils/interfaces/ResponseInterface.ts";
import type {ObjectInterface} from "@/utils/interfaces/stores/ObjectInterface.ts";
import type {StatusInterface} from "@/utils/interfaces/stores/StatusInterface.ts";
import {useI18n} from "petite-vue-i18n";

// Define i18n
const {t} = useI18n();

// Define stores
const errorStore = useErrorStore();
const objectStore = useObjectStore();

// Define refs
const associatedObjects = ref<ObjectInterface[]>([]);

// Define functions
function formatObjectType(single_link: ObjectInterface) : string {
    const object_type = single_link.object_type ?? ""
	const short_object: string = shortObjectDictionary[object_type] ?? "Unk";

	return `${short_object}-${single_link.id}`;
}

async function loadData() {
    // Construct the url
    const url = objectStore.destination === "customer"
        ? `/api/v1/organisation/${objectStore.parent_id}/customer/${objectStore.id}/associated_objects/`
        : `/api/v1/organisation/${objectStore.id}/associated_objects/`;

    const response = await safeFetch(
        url,
        {
            method: 'GET',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFTOKEN': getCsrfToken(),
            },
        }
    );

    switch (response.status) {
        case 200: {
            const data: ResponseInterface = await response.json();
			associatedObjects.value = data.results as ObjectInterface[];
            break;
        }
        default:
            errorStore.setError(response.statusText);
            errorStore.showErrorModal = true;
            break;
    }
}

// On Mounted
onMounted(async () => {
    await loadData();
});
</script>

<template>
    <div class="associated-objects">
        <div class="single-object"
             v-if="associatedObjects.length > 0"
             v-for="item in associatedObjects"
             :key="`${item.object_type}-${item.id}`"
        >
			<div class="link-object-info">
				<p>
					<strong>{{ formatObjectType(item) }}:</strong> {{ (item.status as StatusInterface | null)?.status ?? "" }}
				</p>
				<h4>{{ item.title }}</h4>
			</div>
        </div>
		<p v-else
           class="no-results"
           role="status"
        >
            {{ t("associated_objects.no_objects") }}
        </p>
    </div>
</template>

<style scoped>
.associated-objects {
    display: flex;
    flex-direction: column;
    margin-bottom: 2rem;
    padding-top: 1rem;

    > .single-object {
        display: flex;
        flex-direction: column;
        border: 1px black dashed;
        padding: 0.5rem;
        margin-bottom: 1rem;
    }
}

</style>