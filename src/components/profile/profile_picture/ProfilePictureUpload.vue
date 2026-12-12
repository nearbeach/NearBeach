<script setup lang="ts">
import { computed, ref } from 'vue';
import { WlkButton, WlkCard, WlkCardHeader } from 'whelk-ui';
import { useI18n } from 'petite-vue-i18n';
import ProfilePicture from '@/components/prefab/profile_picture/ProfilePicture.vue';
import { firstError, profileApi } from '@/composables/profileApi.ts';
import { useUserStore } from '@/stores/user/user.ts';

const { t } = useI18n();
const userStore = useUserStore();

const fileInput = ref<HTMLInputElement | null>(null);
const isBusy = ref<boolean>(false);
const message = ref<string>('');
const errorMessage = ref<string>('');

const hasPicture = computed(() => !!userStore.profile_picture_path);

function storePicture(data: Record<string, string | null>): void {
    userStore.$patch({
        profile_picture: data.profile_picture ?? '',
        profile_picture_path: data.profile_picture_path ?? '',
    });
}

async function upload(): Promise<void> {
    const file = fileInput.value?.files?.[0];
    if (!file) return;

    isBusy.value = true;
    message.value = '';
    errorMessage.value = '';

    const form = new FormData();
    form.append('file', file);
    const result = await profileApi<Record<string, string | null>>(
        'picture/',
        'POST',
        form
    );
    isBusy.value = false;
    if (fileInput.value) fileInput.value.value = '';

    if (result.status === 200) {
        storePicture(result.data);
        message.value = t('profile_picture.saved');
        return;
    }
    errorMessage.value =
        result.status === 400
            ? firstError(result.data, result.statusText)
            : result.statusText;
}

async function remove(): Promise<void> {
    isBusy.value = true;
    message.value = '';
    errorMessage.value = '';

    const result = await profileApi<Record<string, string | null>>(
        'picture/',
        'DELETE'
    );
    isBusy.value = false;

    if (result.status === 200) {
        storePicture(result.data);
        message.value = t('profile_picture.removed');
        return;
    }
    errorMessage.value = result.statusText;
}
</script>

<template>
    <WlkCard class="profile-picture-upload">
        <WlkCardHeader>
            <h2>{{ t('profile_picture.title') }}</h2>
        </WlkCardHeader>

        <p v-if="errorMessage" class="error-message" role="alert">
            {{ errorMessage }}
        </p>
        <p v-if="message" class="success-message" role="status">
            {{ message }}
        </p>

        <div class="profile-picture-upload--preview">
            <ProfilePicture
                :url="userStore.profile_picture_path"
                :name="userStore.first_name"
            />
        </div>

        <label for="profile-picture-file">{{
            t('profile_picture.choose')
        }}</label>
        <input
            id="profile-picture-file"
            ref="fileInput"
            type="file"
            accept="image/png,image/jpeg,image/webp,image/gif"
            :disabled="isBusy"
            v-on:change="upload"
        />
        <p class="help-text">{{ t('profile_picture.help') }}</p>

        <WlkButton
            v-if="hasPicture"
            class="danger"
            :disabled="isBusy"
            v-on:click="remove"
        >
            {{ t('profile_picture.remove') }}
        </WlkButton>
    </WlkCard>
</template>

<style scoped>
.profile-picture-upload {
    > .profile-picture-upload--preview {
        width: 8rem;
        height: 8rem;
        margin-bottom: 0.5rem;
        overflow: hidden;
        border-radius: 50%;
    }

    .help-text {
        color: var(--text-muted);
        font-size: 0.875rem;
    }

    .error-message {
        color: var(--text-red);
        font-weight: bold;
    }
}
</style>
