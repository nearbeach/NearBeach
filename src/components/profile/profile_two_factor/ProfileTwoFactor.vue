<script setup lang="ts">
import { computed, onMounted, ref } from 'vue';
import {
    WlkButton,
    WlkCard,
    WlkCardHeader,
    WlkPasswordInput,
    WlkTextInput,
} from 'whelk-ui';
import { useI18n } from 'petite-vue-i18n';
import { firstError, profileApi } from '@/composables/profileApi.ts';

interface TwoFactorStatus {
    methods: string[];
    email: string;
    recovery_codes_remaining: number;
}

const { t } = useI18n();

const status = ref<TwoFactorStatus>({
    methods: [],
    email: '',
    recovery_codes_remaining: 0,
});
const isLoaded = ref<boolean>(false);
const errorMessage = ref<string>('');
const message = ref<string>('');

// TOTP enrolment
const qrCode = ref<string>('');
const secret = ref<string>('');
const totpCode = ref<string>('');

// Email enrolment
const isEmailPending = ref<boolean>(false);
const emailCode = ref<string>('');

// Needed to switch a method off or to make new recovery codes
const currentPassword = ref<string>('');
const recoveryCodes = ref<string[]>([]);

const hasTotp = computed(() => status.value.methods.includes('totp'));
const hasEmail = computed(() => status.value.methods.includes('email'));
const hasAnyMethod = computed(() => status.value.methods.length > 0);

function fail(result: {
    status: number;
    statusText: string;
    data: unknown;
}): void {
    errorMessage.value =
        result.status === 400 || result.status === 409
            ? firstError(result.data, result.statusText)
            : result.statusText;
}

async function loadStatus(): Promise<void> {
    const result = await profileApi<TwoFactorStatus>('two_factor/', 'GET');
    if (result.status === 200) {
        status.value = result.data;
        isLoaded.value = true;
        return;
    }
    fail(result);
}

function reset(): void {
    errorMessage.value = '';
    message.value = '';
}

async function beginTotp(): Promise<void> {
    reset();
    const result = await profileApi<{ qr_code: string; secret: string }>(
        'two_factor/totp_begin/',
        'POST'
    );
    if (result.status === 201) {
        qrCode.value = result.data.qr_code;
        secret.value = result.data.secret;
        return;
    }
    fail(result);
}

async function confirmTotp(): Promise<void> {
    reset();
    const result = await profileApi<TwoFactorStatus>(
        'two_factor/totp_confirm/',
        'POST',
        { code: totpCode.value }
    );
    if (result.status === 200) {
        status.value = result.data;
        qrCode.value = '';
        secret.value = '';
        totpCode.value = '';
        message.value = t('profile_two_factor.totp_enabled');
        return;
    }
    fail(result);
}

async function beginEmail(): Promise<void> {
    reset();
    const result = await profileApi('two_factor/email_begin/', 'POST');
    if (result.status === 201) {
        isEmailPending.value = true;
        return;
    }
    fail(result);
}

async function confirmEmail(): Promise<void> {
    reset();
    const result = await profileApi<TwoFactorStatus>(
        'two_factor/email_confirm/',
        'POST',
        { code: emailCode.value }
    );
    if (result.status === 200) {
        status.value = result.data;
        isEmailPending.value = false;
        emailCode.value = '';
        message.value = t('profile_two_factor.email_enabled');
        return;
    }
    fail(result);
}

async function disable(method: 'totp' | 'email'): Promise<void> {
    reset();
    const result = await profileApi<TwoFactorStatus>(
        'two_factor/disable/',
        'POST',
        {
            method,
            current_password: currentPassword.value,
        }
    );
    if (result.status === 200) {
        status.value = result.data;
        currentPassword.value = '';
        if (!result.data.methods.length) recoveryCodes.value = [];
        message.value = t('profile_two_factor.disabled');
        return;
    }
    fail(result);
}

async function makeRecoveryCodes(): Promise<void> {
    reset();
    const result = await profileApi<{ codes: string[] }>(
        'two_factor/recovery_codes/',
        'POST',
        {
            current_password: currentPassword.value,
        }
    );
    if (result.status === 201) {
        recoveryCodes.value = result.data.codes;
        currentPassword.value = '';
        await loadStatus();
        return;
    }
    fail(result);
}

onMounted(loadStatus);
</script>

<template>
    <WlkCard class="profile-two-factor">
        <WlkCardHeader>
            <h2>{{ t('profile_two_factor.title') }}</h2>
            <p class="sub-text">{{ t('profile_two_factor.sub_title') }}</p>
        </WlkCardHeader>

        <p v-if="errorMessage" class="error-message" role="alert">
            {{ errorMessage }}
        </p>
        <p v-if="message" class="success-message" role="status">
            {{ message }}
        </p>

        <template v-if="isLoaded">
            <section
                class="profile-two-factor--method"
                aria-labelledby="two-factor-totp"
            >
                <h3 id="two-factor-totp">
                    {{ t('profile_two_factor.totp_title') }}
                </h3>
                <p v-if="hasTotp">{{ t('profile_two_factor.on') }}</p>
                <template v-else-if="qrCode">
                    <p>{{ t('profile_two_factor.totp_scan') }}</p>
                    <img
                        :src="qrCode"
                        :alt="t('profile_two_factor.qr_alt')"
                        width="200"
                        height="200"
                    />
                    <p>
                        {{ t('profile_two_factor.totp_secret') }}
                        <code>{{ secret }}</code>
                    </p>
                    <WlkTextInput
                        :label="t('profile_two_factor.code')"
                        v-model="totpCode"
                    />
                    <WlkButton
                        class="primary"
                        :disabled="totpCode === ''"
                        v-on:click="confirmTotp"
                    >
                        {{ t('profile_two_factor.confirm') }}
                    </WlkButton>
                </template>
                <WlkButton v-else v-on:click="beginTotp">{{
                    t('profile_two_factor.set_up')
                }}</WlkButton>
            </section>

            <section
                class="profile-two-factor--method"
                aria-labelledby="two-factor-email"
            >
                <h3 id="two-factor-email">
                    {{ t('profile_two_factor.email_title') }}
                </h3>
                <p v-if="hasEmail">{{ t('profile_two_factor.on') }}</p>
                <template v-else-if="isEmailPending">
                    <p>
                        {{
                            t('profile_two_factor.email_sent', {
                                email: status.email,
                            })
                        }}
                    </p>
                    <WlkTextInput
                        :label="t('profile_two_factor.code')"
                        v-model="emailCode"
                    />
                    <WlkButton
                        class="primary"
                        :disabled="emailCode === ''"
                        v-on:click="confirmEmail"
                    >
                        {{ t('profile_two_factor.confirm') }}
                    </WlkButton>
                </template>
                <WlkButton v-else v-on:click="beginEmail">{{
                    t('profile_two_factor.set_up')
                }}</WlkButton>
            </section>

            <section
                v-if="hasAnyMethod"
                class="profile-two-factor--method"
                aria-labelledby="two-factor-manage"
            >
                <h3 id="two-factor-manage">
                    {{ t('profile_two_factor.manage_title') }}
                </h3>
                <p>{{ t('profile_two_factor.password_needed') }}</p>
                <WlkPasswordInput
                    :label="t('profile_two_factor.current_password')"
                    v-model="currentPassword"
                />

                <div class="profile-two-factor--actions">
                    <WlkButton
                        v-if="hasTotp"
                        class="danger"
                        :disabled="currentPassword === ''"
                        v-on:click="disable('totp')"
                    >
                        {{ t('profile_two_factor.disable_totp') }}
                    </WlkButton>
                    <WlkButton
                        v-if="hasEmail"
                        class="danger"
                        :disabled="currentPassword === ''"
                        v-on:click="disable('email')"
                    >
                        {{ t('profile_two_factor.disable_email') }}
                    </WlkButton>
                    <WlkButton
                        :disabled="currentPassword === ''"
                        v-on:click="makeRecoveryCodes"
                    >
                        {{ t('profile_two_factor.make_recovery_codes') }}
                    </WlkButton>
                </div>

                <p>
                    {{
                        t('profile_two_factor.recovery_remaining', {
                            count: status.recovery_codes_remaining,
                        })
                    }}
                </p>

                <div
                    v-if="recoveryCodes.length"
                    class="profile-two-factor--codes"
                >
                    <p>{{ t('profile_two_factor.recovery_save') }}</p>
                    <ul>
                        <li v-for="code in recoveryCodes" :key="code">
                            <code>{{ code }}</code>
                        </li>
                    </ul>
                </div>
            </section>
        </template>
    </WlkCard>
</template>

<style scoped>
.profile-two-factor {
    .profile-two-factor--method {
        border-top: 1px solid var(--border-muted);
        padding: 0.5rem 0;
    }

    .profile-two-factor--actions {
        display: flex;
        flex-wrap: wrap;
        gap: 0.5rem;
    }

    .profile-two-factor--codes ul {
        columns: 2;
        list-style: none;
        padding: 0;
    }

    .error-message {
        color: var(--text-red);
        font-weight: bold;
    }
}
</style>
