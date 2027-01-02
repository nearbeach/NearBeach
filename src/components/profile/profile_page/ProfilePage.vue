<script setup lang="ts">
import { useI18n } from 'petite-vue-i18n';
import { ProfileDetails } from '@/components/profile/profile_details';
import { ProfilePictureUpload } from '@/components/profile/profile_picture';
import { ProfilePassword } from '@/components/profile/profile_password';
import { ProfileTwoFactor } from '@/components/profile/profile_two_factor';
import { ProfileOAuthApplications } from '@/components/profile/profile_oauth_applications';
import { ProfileCalendarSync } from '@/components/profile/profile_calendar_sync';

const { t } = useI18n();
</script>

<template>
    <div class="profile-page">
        <h1 id="main-title">{{ t('profile_page.title') }}</h1>

        <ProfileDetails />
        <ProfilePictureUpload />
        <ProfilePassword />
        <ProfileTwoFactor />
        <ProfileCalendarSync />
        <ProfileOAuthApplications />
    </div>
</template>

<style scoped>
.profile-page {
    display: flex;
    flex-direction: column;
    gap: 1rem;
    margin: 0 auto;
    padding: 0.5rem;
    max-width: var(--medium-grid-width);

    @media (--medium-screen) {
        padding: 1rem;
    }
}
</style>
