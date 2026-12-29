<script lang="ts" setup>
import {useNavStore} from '@/stores/nav/nav.ts';
import {Menu} from '@lucide/vue'
import {computed, ref} from 'vue';
import router from '@/router/router.ts';
import {useUserStore} from '@/stores/user/user.ts';
import ProfilePicture from '@/components/prefab/profile_picture/ProfilePicture.vue';
import {WlkDropDown, WlkDropDownItem} from "whelk-ui";
import {useI18n} from "petite-vue-i18n";

// Define i18n
const {t} = useI18n();

// Define Stores
const navStore = useNavStore();
const userStore = useUserStore();

// Define Refs
const dropdownModel = ref<boolean>(false);

// Computed
const toggleMenuText = computed(() => {
	return navStore.isNavOpen
		? 'Close Navigation Menu'
		: 'Open Navigation Menu';
});

// Define Methods
function logout(): void {
    window.location.href = "/logout/";
}

function navigate(url: string) {
    router.push(`/${url}/`);

    dropdownModel.value = false;
}

function openNav(): void {
	navStore.toggleNav();
}
</script>

<template>
	<header role="banner">
		<div class="header--show-menu">
			<button :aria-label="toggleMenuText"
			        v-on:click="openNav"
			>
				<Menu :size="36" aria-hidden="true"/>
			</button>
		</div>
		<div class="nearbeach-logo" aria-hidden="true"></div>
        <WlkDropDown v-model="dropdownModel">
            <template v-slot:button>
			    <ProfilePicture :url="userStore.profile_picture_path" :name="userStore.first_name"/>
			    <!-- The drop down has no label prop, so name its button with hidden text -->
			    <span class="hidden-visually">{{t("header.profile_aria_label")}}</span>
            </template>
            <template v-slot:drop-down-items>
				<WlkDropDownItem v-on:click="navigate('planner')">
					{{t("header.my_planner")}}
				</WlkDropDownItem>
				<WlkDropDownItem v-on:click="navigate('profile')">
					{{t("header.my_profile")}}
				</WlkDropDownItem>
				<WlkDropDownItem v-on:click="logout">
					{{t("header.logout")}}
				</WlkDropDownItem>
            </template>

        </WlkDropDown>
	</header>
</template>

<style scoped>
header {
	background-color: white;
	position: sticky;
	top: 0;
	width: calc(100vw - 20px);
	height: calc(60px - 8px);
	display: flex;
	flex-direction: row;
	padding: 4px 10px;
	justify-content: space-between;

	@media (--small-screen) {
		height: calc(45px - 8px);
	}

	> .header--show-menu {
		display: flex;
		justify-content: center;
		align-items: center;

		> button {
			background: none;
			border: none;
			padding: 0.5rem;

			> svg {
				@media (--small-screen) {
					width: 16px;
					height: 16px;
				}
			}
		}
	}

	> .nearbeach-logo {
		background-image: url('../../assets/nearbeach_logo.svg');
		background-repeat: no-repeat;
		background-position: center;
		width: 100%;
		height: 36px;
		margin: auto;

		@media (--small-screen) {
			height: 27px;
			margin-top: 7px;
		}
	}

	> .header--profile {
		width: 50px;
		min-width: 50px;
		height: 50px;
		min-height: 50px;
		border-radius: 50%;
		object-fit: cover;
		background-color: #0a3069;
		border: none;
		padding: 0;
		cursor: pointer;
		overflow: hidden;

		@media (--small-screen) {
			width: 32px;
			min-width: 32px;
			height: 32px;
			min-height: 32px;
		}
	}
}
</style>
