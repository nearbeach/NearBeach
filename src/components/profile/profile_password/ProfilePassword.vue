<script setup lang="ts">
import { computed, ref } from 'vue';
import {
    WlkButton,
    WlkCard,
    WlkCardFooter,
    WlkCardHeader,
    WlkPasswordInput,
} from 'whelk-ui';
import { useI18n } from 'petite-vue-i18n';
import { firstError, profileApi } from '@/composables/profileApi.ts';

const { t } = useI18n();

const currentPassword = ref<string>('');
const newPassword = ref<string>('');
const confirmPassword = ref<string>('');
const isSaving = ref<boolean>(false);
const message = ref<string>('');
const errorMessage = ref<string>('');

const isDisabled = computed(
    () =>
        currentPassword.value === '' ||
        newPassword.value === '' ||
        confirmPassword.value === ''
);

async function changePassword(): Promise<void> {
    message.value = '';
    errorMessage.value = '';

    if (newPassword.value !== confirmPassword.value) {
        errorMessage.value = t('profile_password.non_matching');
        return;
    }

    isSaving.value = true;
    const result = await profileApi('password/', 'POST', {
        current_password: currentPassword.value,
        new_password: newPassword.value,
    });
    isSaving.value = false;

    if (result.status === 200) {
        message.value = t('profile_password.changed');
        currentPassword.value = '';
        newPassword.value = '';
        confirmPassword.value = '';
        return;
    }

    errorMessage.value =
        result.status === 400
            ? firstError(result.data, result.statusText)
            : result.statusText;
}
</script>

<template>
    <WlkCard class="profile-password">
        <WlkCardHeader>
            <h2>{{ t('profile_password.title') }}</h2>
        </WlkCardHeader>

        <p v-if="errorMessage" class="error-message" role="alert">
            {{ errorMessage }}
        </p>
        <p v-if="message" class="success-message" role="status">
            {{ message }}
        </p>

        <WlkPasswordInput
            :label="t('profile_password.current_password')"
            :isRequired="true"
            v-model="currentPassword"
        />
        <WlkPasswordInput
            :label="t('profile_password.new_password')"
            :isRequired="true"
            v-model="newPassword"
        />
        <WlkPasswordInput
            :label="t('profile_password.confirm_password')"
            :isRequired="true"
            v-model="confirmPassword"
        />

        <WlkCardFooter>
            <WlkButton
                class="primary"
                :is-action-running="isSaving"
                :disabled="isDisabled"
                v-on:click="changePassword"
            >
                <template v-slot:default>{{
                    t('profile_password.change_password')
                }}</template>
                <template v-slot:action-state>{{
                    t('profile_password.changing')
                }}</template>
            </WlkButton>
        </WlkCardFooter>
    </WlkCard>
</template>

<style scoped>
.profile-password .error-message {
    color: var(--text-red);
    font-weight: bold;
}
</style>
