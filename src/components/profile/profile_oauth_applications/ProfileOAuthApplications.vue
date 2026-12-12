<script setup lang="ts">
import { onMounted, ref } from 'vue';
import {
    required,
    WlkButton,
    WlkCard,
    WlkCardHeader,
    WlkTextInput,
} from 'whelk-ui';
import { useI18n } from 'petite-vue-i18n';
import { firstError, profileApi } from '@/composables/profileApi.ts';

interface OAuthApplication {
    id: number;
    name: string;
    client_id: string;
    client_type: string;
    authorization_grant_type: string;
    redirect_uris: string;
}

const { t } = useI18n();

const applications = ref<OAuthApplication[]>([]);
const errorMessage = ref<string>('');
const message = ref<string>('');

// Shown once, straight after create or regenerate
const revealedSecret = ref<{
    name: string;
    client_id: string;
    secret: string;
} | null>(null);

const nameModel = ref<string>('');
const grantModel = ref<string>('authorization-code');
const clientTypeModel = ref<string>('confidential');
const redirectModel = ref<string>('');

function fail(result: {
    status: number;
    statusText: string;
    data: unknown;
}): void {
    errorMessage.value =
        result.status === 400
            ? firstError(result.data, result.statusText)
            : result.statusText;
}

async function load(): Promise<void> {
    const result = await profileApi<OAuthApplication[]>(
        'oauth_applications/',
        'GET'
    );
    if (result.status === 200) {
        applications.value = result.data;
        return;
    }
    fail(result);
}

async function create(): Promise<void> {
    errorMessage.value = '';
    message.value = '';
    const result = await profileApi<
        OAuthApplication & { client_secret: string }
    >('oauth_applications/', 'POST', {
        name: nameModel.value,
        authorization_grant_type: grantModel.value,
        client_type:
            grantModel.value === 'client-credentials'
                ? 'confidential'
                : clientTypeModel.value,
        redirect_uris: redirectModel.value,
    });
    if (result.status === 201) {
        revealedSecret.value = {
            name: result.data.name,
            client_id: result.data.client_id,
            secret: result.data.client_secret,
        };
        nameModel.value = '';
        redirectModel.value = '';
        await load();
        return;
    }
    fail(result);
}

async function regenerate(application: OAuthApplication): Promise<void> {
    errorMessage.value = '';
    const result = await profileApi<{ client_secret: string }>(
        `oauth_applications/${application.id}/regenerate_secret/`,
        'POST'
    );
    if (result.status === 200) {
        revealedSecret.value = {
            name: application.name,
            client_id: application.client_id,
            secret: result.data.client_secret,
        };
        return;
    }
    fail(result);
}

async function remove(application: OAuthApplication): Promise<void> {
    errorMessage.value = '';
    const result = await profileApi(
        `oauth_applications/${application.id}/`,
        'DELETE'
    );
    if (result.status === 204) {
        message.value = t('profile_oauth.deleted', { name: application.name });
        await load();
        return;
    }
    fail(result);
}

onMounted(load);
</script>

<template>
    <WlkCard class="profile-oauth">
        <WlkCardHeader>
            <h2>{{ t('profile_oauth.title') }}</h2>
            <p class="sub-text">{{ t('profile_oauth.sub_title') }}</p>
        </WlkCardHeader>

        <p v-if="errorMessage" class="error-message" role="alert">
            {{ errorMessage }}
        </p>
        <p v-if="message" class="success-message" role="status">
            {{ message }}
        </p>

        <div v-if="revealedSecret" class="profile-oauth--secret" role="status">
            <p>
                {{
                    t('profile_oauth.secret_once', {
                        name: revealedSecret.name,
                    })
                }}
            </p>
            <p>
                {{ t('profile_oauth.client_id') }}:
                <code>{{ revealedSecret.client_id }}</code>
            </p>
            <p>
                {{ t('profile_oauth.client_secret') }}:
                <code>{{ revealedSecret.secret }}</code>
            </p>
            <WlkButton v-on:click="revealedSecret = null">{{
                t('profile_oauth.hide_secret')
            }}</WlkButton>
        </div>

        <p v-if="applications.length === 0">{{ t('profile_oauth.none') }}</p>
        <ul v-else class="profile-oauth--list">
            <li v-for="application in applications" :key="application.id">
                <div>
                    <strong>{{ application.name }}</strong>
                    <span> ({{ application.authorization_grant_type }})</span>
                    <p>
                        {{ t('profile_oauth.client_id') }}:
                        <code>{{ application.client_id }}</code>
                    </p>
                </div>
                <div class="profile-oauth--actions">
                    <WlkButton
                        v-if="application.client_type === 'confidential'"
                        class="compact"
                        v-on:click="regenerate(application)"
                    >
                        {{ t('profile_oauth.regenerate') }}
                    </WlkButton>
                    <WlkButton
                        class="compact danger"
                        v-on:click="remove(application)"
                    >
                        {{ t('profile_oauth.delete') }}
                    </WlkButton>
                </div>
            </li>
        </ul>

        <h3>{{ t('profile_oauth.new_title') }}</h3>
        <WlkTextInput
            :label="t('profile_oauth.name')"
            :validationRules="[required()]"
            v-model="nameModel"
        />

        <label for="oauth-grant">{{ t('profile_oauth.grant_type') }}</label>
        <select id="oauth-grant" v-model="grantModel">
            <option value="authorization-code">
                {{ t('profile_oauth.grant_authorization_code') }}
            </option>
            <option value="client-credentials">
                {{ t('profile_oauth.grant_client_credentials') }}
            </option>
        </select>

        <template v-if="grantModel === 'authorization-code'">
            <label for="oauth-client-type">{{
                t('profile_oauth.client_type')
            }}</label>
            <select id="oauth-client-type" v-model="clientTypeModel">
                <option value="confidential">
                    {{ t('profile_oauth.confidential') }}
                </option>
                <option value="public">{{ t('profile_oauth.public') }}</option>
            </select>
            <WlkTextInput
                :label="t('profile_oauth.redirect_uris')"
                v-model="redirectModel"
            />
            <p class="help-text">{{ t('profile_oauth.redirect_help') }}</p>
        </template>

        <WlkButton
            class="primary"
            :disabled="
                nameModel === '' ||
                (grantModel === 'authorization-code' && redirectModel === '')
            "
            v-on:click="create"
        >
            {{ t('profile_oauth.create') }}
        </WlkButton>
    </WlkCard>
</template>

<style scoped>
.profile-oauth {
    .profile-oauth--list {
        list-style: none;
        padding: 0;

        > li {
            display: flex;
            justify-content: space-between;
            gap: 0.5rem;
            border-top: 1px solid var(--border-muted);
            padding: 0.5rem 0;
        }
    }

    .profile-oauth--actions {
        display: flex;
        gap: 0.5rem;
        align-items: flex-start;
    }

    .profile-oauth--secret {
        background: var(--bg-dark);
        border: 1px solid var(--border);
        border-radius: var(--border-radius);
        padding: 0.5rem 1rem;
        margin-bottom: 0.5rem;
        word-break: break-all;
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
