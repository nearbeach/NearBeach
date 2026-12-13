<script setup lang="ts">
import { computed, ref } from 'vue';
import {
    maxLength,
    required,
    WlkButton,
    WlkCard,
    WlkCardFooter,
    WlkCardHeader,
    WlkTextInput,
} from 'whelk-ui';
import { useI18n } from 'petite-vue-i18n';
import { firstError, profileApi } from '@/composables/profileApi.ts';
import { applyTheme } from '@/composables/useTheme.ts';
import { useUserStore } from '@/stores/user/user.ts';

const { t } = useI18n();
const userStore = useUserStore();

const firstNameModel = ref<string>(userStore.first_name);
const lastNameModel = ref<string>(userStore.last_name);
const themeModel = ref<string>(userStore.theme === 'dark' ? 'dark' : 'light');
const validation = ref<Record<string, boolean>>({
    first_name: true,
    last_name: true,
});
const isSaving = ref<boolean>(false);
const message = ref<string>('');
const errorMessage = ref<string>('');

const isSaveDisabled = computed(() =>
    Object.values(validation.value).some((valid) => !valid)
);

async function save(): Promise<void> {
    isSaving.value = true;
    message.value = '';
    errorMessage.value = '';

    const result = await profileApi<Record<string, string>>('', 'PATCH', {
        first_name: firstNameModel.value,
        last_name: lastNameModel.value,
        theme: themeModel.value,
    });
    isSaving.value = false;

    if (result.status === 200) {
        userStore.$patch({
            first_name: result.data.first_name,
            last_name: result.data.last_name,
            theme: result.data.theme,
        });
        applyTheme(result.data.theme);
        message.value = t('profile_details.saved');
        return;
    }

    errorMessage.value =
        result.status === 400
            ? firstError(result.data, result.statusText)
            : result.statusText;
}
</script>

<template>
    <WlkCard class="profile-details">
        <WlkCardHeader>
            <h2>{{ t('profile_details.title') }}</h2>
        </WlkCardHeader>

        <p v-if="errorMessage" class="error-message" role="alert">
            {{ errorMessage }}
        </p>
        <p v-if="message" class="success-message" role="status">
            {{ message }}
        </p>

        <div class="profile-details--names">
            <WlkTextInput
                :label="t('profile_details.first_name')"
                :validationRules="[required(), maxLength(150)]"
                v-model="firstNameModel"
                v-on:change="
                    (event: { isValid: boolean }) =>
                        (validation.first_name = event.isValid)
                "
            />
            <WlkTextInput
                :label="t('profile_details.last_name')"
                :validationRules="[required(), maxLength(150)]"
                v-model="lastNameModel"
                v-on:change="
                    (event: { isValid: boolean }) =>
                        (validation.last_name = event.isValid)
                "
            />
        </div>

        <div class="profile-details--email">
            <label for="profile-email">{{ t('profile_details.email') }}</label>
            <input
                id="profile-email"
                type="email"
                :value="userStore.email"
                readonly
                aria-describedby="profile-email-help"
            />
            <p id="profile-email-help" class="help-text">
                {{ t('profile_details.email_help') }}
            </p>
        </div>

        <fieldset class="profile-details--theme">
            <legend>{{ t('profile_details.theme') }}</legend>
            <label>
                <input
                    type="radio"
                    name="theme"
                    value="light"
                    v-model="themeModel"
                />
                {{ t('profile_details.theme_light') }}
            </label>
            <label>
                <input
                    type="radio"
                    name="theme"
                    value="dark"
                    v-model="themeModel"
                />
                {{ t('profile_details.theme_dark') }}
            </label>
        </fieldset>

        <WlkCardFooter>
            <WlkButton
                class="primary"
                :is-action-running="isSaving"
                :disabled="isSaveDisabled"
                v-on:click="save"
            >
                <template v-slot:default>{{
                    t('profile_details.save')
                }}</template>
                <template v-slot:action-state>{{
                    t('profile_details.saving')
                }}</template>
            </WlkButton>
        </WlkCardFooter>
    </WlkCard>
</template>

<style scoped>
.profile-details {
    > .profile-details--names {
        display: flex;
        flex-direction: column;
        gap: 0.5rem;

        @media (--medium-screen) {
            flex-direction: row;

            > * {
                flex: 1;
            }
        }
    }

    > .profile-details--email {
        display: flex;
        flex-direction: column;
        margin: 0.5rem 0;

        > input {
            background: var(--bg-dark);
            color: var(--text-muted);
            border: 1px solid var(--border-muted);
            border-radius: var(--border-radius);
            padding: 0.5rem;
        }
    }

    > .profile-details--theme {
        border: none;
        padding: 0;
        margin: 0.5rem 0;

        > label {
            margin-right: 1rem;
        }
    }

    .help-text {
        color: var(--text-muted);
        font-size: 0.875rem;
        margin: 0.25rem 0 0 0;
    }

    .error-message {
        color: var(--text-red);
        font-weight: bold;
    }
}
</style>
