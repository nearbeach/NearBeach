<script setup lang="ts">
import { computed, onMounted, ref } from 'vue';
import { WlkButton, WlkCard, WlkCardHeader } from 'whelk-ui';
import { useI18n } from 'petite-vue-i18n';
import { firstError, profileApi } from '@/composables/profileApi.ts';
import { navigateTo } from './navigateTo.ts';

type SyncMethod = 'off' | 'ics' | 'google' | 'microsoft';
type ProviderName = 'google' | 'microsoft';

interface ProviderStatus {
    configured: boolean;
    connected: boolean;
    account_email: string;
    needs_reconnect: boolean;
}

interface CalendarSyncStatus {
    method: SyncMethod;
    email: string;
    providers: Record<ProviderName, ProviderStatus>;
    failed_count: number;
    pending_count: number;
}

const PROVIDERS: ProviderName[] = ['google', 'microsoft'];
const METHODS: SyncMethod[] = ['off', 'ics', 'google', 'microsoft'];
// The calendar_error codes CalendarSyncProfileService can send back
const REDIRECT_ERRORS = [
    'invalid_state',
    'provider_denied',
    'not_configured',
    'token_exchange_failed',
];

const { t } = useI18n();

const status = ref<CalendarSyncStatus | null>(null);
const chosen = ref<SyncMethod>('off');
const errorMessage = ref<string>('');
const message = ref<string>('');
const isSaving = ref<boolean>(false);

const isChanged = computed(
    () => status.value !== null && chosen.value !== status.value.method
);

function isProvider(method: SyncMethod): method is ProviderName {
    return method === 'google' || method === 'microsoft';
}

/** Google/Microsoft can only be picked once connected; .ics needs an email address to send to */
function isAvailable(method: SyncMethod): boolean {
    if (status.value === null) return false;
    if (method === 'ics') return status.value.email !== '';
    if (isProvider(method)) {
        const provider = status.value.providers[method];
        return (
            provider.configured &&
            provider.connected &&
            !provider.needs_reconnect
        );
    }
    return true;
}

function apply(result: CalendarSyncStatus): void {
    status.value = result;
    chosen.value = result.method;
}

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

function reset(): void {
    errorMessage.value = '';
    message.value = '';
}

/** After Google/Microsoft send the browser back, the callback lands here with ?calendar= or ?calendar_error= */
function readRedirectResult(): void {
    const params = new URLSearchParams(window.location.search);
    const connected = params.get('calendar');
    const error = params.get('calendar_error');
    if (connected === 'connected') {
        message.value = t('profile_calendar_sync.connected');
    } else if (error) {
        errorMessage.value = REDIRECT_ERRORS.includes(error)
            ? t(`profile_calendar_sync.error_${error}`)
            : t('profile_calendar_sync.error_generic');
    }
    if (connected || error) {
        params.delete('calendar');
        params.delete('calendar_error');
        params.delete('provider');
        const query = params.toString();
        window.history.replaceState(
            window.history.state,
            '',
            `${window.location.pathname}${query ? `?${query}` : ''}`
        );
    }
}

async function load(): Promise<void> {
    const result = await profileApi<CalendarSyncStatus>(
        'calendar_sync/',
        'GET'
    );
    if (result.status === 200) {
        apply(result.data);
        return;
    }
    fail(result);
}

async function save(): Promise<void> {
    reset();
    isSaving.value = true;
    const result = await profileApi<CalendarSyncStatus>(
        'calendar_sync/',
        'PATCH',
        {
            method: chosen.value,
        }
    );
    isSaving.value = false;
    if (result.status === 200) {
        apply(result.data);
        message.value = t('profile_calendar_sync.saved');
        return;
    }
    fail(result);
}

/** A full page navigation: the server redirects on to the provider's consent screen */
function connect(provider: ProviderName): void {
    navigateTo(`/api/v1/profile/calendar_sync/${provider}/connect/`);
}

async function disconnect(provider: ProviderName): Promise<void> {
    reset();
    const result = await profileApi<CalendarSyncStatus>(
        `calendar_sync/${provider}/`,
        'DELETE'
    );
    if (result.status === 200) {
        apply(result.data);
        message.value = t('profile_calendar_sync.disconnected');
        return;
    }
    fail(result);
}

async function retry(): Promise<void> {
    reset();
    const result = await profileApi<CalendarSyncStatus>(
        'calendar_sync/retry/',
        'POST'
    );
    if (result.status === 200) {
        apply(result.data);
        message.value = t('profile_calendar_sync.retrying');
        return;
    }
    fail(result);
}

onMounted(async () => {
    readRedirectResult();
    await load();
});
</script>

<template>
    <WlkCard class="profile-calendar-sync">
        <WlkCardHeader>
            <h2>{{ t('profile_calendar_sync.title') }}</h2>
            <p class="sub-text">{{ t('profile_calendar_sync.sub_title') }}</p>
        </WlkCardHeader>

        <p v-if="errorMessage" class="error-message" role="alert">
            {{ errorMessage }}
        </p>
        <p v-if="message" class="success-message" role="status">
            {{ message }}
        </p>

        <template v-if="status">
            <fieldset class="profile-calendar-sync--methods">
                <legend>{{ t('profile_calendar_sync.method_legend') }}</legend>
                <label
                    v-for="method in METHODS"
                    :key="method"
                    class="profile-calendar-sync--method"
                >
                    <input
                        type="radio"
                        name="calendar-sync-method"
                        :value="method"
                        v-model="chosen"
                        :disabled="!isAvailable(method)"
                    />
                    <span>
                        {{ t(`profile_calendar_sync.method_${method}`) }}
                        <span class="sub-text">
                            {{
                                t(`profile_calendar_sync.method_${method}_hint`)
                            }}
                        </span>
                    </span>
                </label>
                <WlkButton
                    class="primary"
                    :disabled="!isChanged || isSaving"
                    v-on:click="save"
                >
                    {{ t('profile_calendar_sync.save') }}
                </WlkButton>
            </fieldset>

            <section
                class="profile-calendar-sync--accounts"
                aria-labelledby="calendar-sync-accounts"
            >
                <h3 id="calendar-sync-accounts">
                    {{ t('profile_calendar_sync.accounts_title') }}
                </h3>
                <div
                    v-for="provider in PROVIDERS"
                    :key="provider"
                    class="profile-calendar-sync--account"
                >
                    <h4>
                        {{ t(`profile_calendar_sync.method_${provider}`) }}
                    </h4>
                    <p
                        v-if="!status.providers[provider].configured"
                        class="sub-text"
                    >
                        {{ t('profile_calendar_sync.not_configured') }}
                    </p>
                    <template v-else-if="status.providers[provider].connected">
                        <p>
                            {{
                                t('profile_calendar_sync.connected_as', {
                                    email: status.providers[provider]
                                        .account_email,
                                })
                            }}
                        </p>
                        <p
                            v-if="status.providers[provider].needs_reconnect"
                            class="error-message"
                            role="alert"
                        >
                            {{ t('profile_calendar_sync.needs_reconnect') }}
                        </p>
                        <div class="profile-calendar-sync--actions">
                            <WlkButton
                                v-if="
                                    status.providers[provider].needs_reconnect
                                "
                                class="primary"
                                v-on:click="connect(provider)"
                            >
                                {{ t('profile_calendar_sync.reconnect') }}
                            </WlkButton>
                            <WlkButton
                                class="danger"
                                v-on:click="disconnect(provider)"
                            >
                                {{ t('profile_calendar_sync.disconnect') }}
                            </WlkButton>
                        </div>
                    </template>
                    <WlkButton v-else v-on:click="connect(provider)">
                        {{ t('profile_calendar_sync.connect') }}
                    </WlkButton>
                </div>
            </section>

            <section
                v-if="status.failed_count > 0"
                class="profile-calendar-sync--failed"
                aria-labelledby="calendar-sync-failed"
            >
                <h3 id="calendar-sync-failed">
                    {{ t('profile_calendar_sync.failed_title') }}
                </h3>
                <p>
                    {{
                        t('profile_calendar_sync.failed_count', {
                            count: status.failed_count,
                        })
                    }}
                </p>
                <WlkButton v-on:click="retry">
                    {{ t('profile_calendar_sync.retry') }}
                </WlkButton>
            </section>
        </template>
    </WlkCard>
</template>

<style scoped>
.profile-calendar-sync {
    .profile-calendar-sync--methods {
        border: none;
        display: flex;
        flex-direction: column;
        gap: 0.5rem;
        margin: 0;
        padding: 0;

        legend {
            font-family: 'Roboto', sans-serif;
            font-size: 1.25rem;
            margin-bottom: 0.5rem;
        }

        .wlk-button {
            align-self: flex-start;
        }
    }

    .profile-calendar-sync--method {
        align-items: flex-start;
        display: flex;
        gap: 0.5rem;

        input {
            margin-top: 0.4rem;
        }

        .sub-text {
            display: block;
            font-size: 1rem;
            margin: 0;
        }
    }

    .profile-calendar-sync--account .sub-text {
        margin: 0 0 0.5rem;
    }

    .profile-calendar-sync--accounts,
    .profile-calendar-sync--failed {
        border-top: 1px solid var(--border-muted);
        padding: 0.5rem 0;
    }

    .profile-calendar-sync--account {
        padding: 0.25rem 0;
    }

    .profile-calendar-sync--actions {
        display: flex;
        flex-wrap: wrap;
        gap: 0.5rem;
    }

    .error-message {
        color: var(--text-red);
        font-weight: bold;
    }
}
</style>
