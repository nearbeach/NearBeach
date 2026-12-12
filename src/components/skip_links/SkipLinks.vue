<script setup lang="ts">
import {ref, watch} from 'vue';
import {useRoute} from 'vue-router';
import {useI18n} from "petite-vue-i18n";

// Define i18n
const {t} = useI18n();

const route = useRoute();
const backToTop = ref();

// Define watch
watch(
	() => route.path,
	() => {
		backToTop.value.focus();
	}
);

// Define functions
function skipToMain() {
	const main = document.getElementById('main')
	if (!main) return

	// Make it programmatically focusable if it isn't already
	if (!main.hasAttribute('tabindex')) {
		main.setAttribute('tabindex', '-1')
	}

	main.focus();

	// We have an issue with the header - we need to offset it by the height of the header
	const mainPosition = main.getBoundingClientRect().top;
	window.scrollTo({
		top: mainPosition + window.scrollY - 60,
		 behavior: 'smooth'
	})

	// Optional: remove tabindex after blur so it's not in the normal tab order
	main.addEventListener('blur', () => {
		main.removeAttribute('tabindex')
	}, {once: true})
}
</script>

<template>
	<span ref="backToTop" tabindex="-1"/>
	<ul class="skip-links">
		<li>
			<!--suppress HtmlUnknownAnchorTarget -->
			<a href="#main"
			   ref="skipLink"
			   class="skip-link"
			   @click.prevent="skipToMain"
			>
				{{ t('skip_links.skip_to_main') }}
			</a>
		</li>
	</ul>
</template>

<style scoped>
.skip-links {
	list-style: none;
	margin: 0;

	> li > .skip-link {
		white-space: nowrap;
		margin: 1em auto 1em -72px;
		top: 0;
		position: fixed;
		left: 50%;
		opacity: 0;

		&:focus {
			opacity: 1;
			background-color: white;
			color: black;
			padding: 0.5em;
			border: 1px solid black;
			z-index: 1000;
		}
	}
}
</style>
