// stores/nav.ts
import { defineStore } from "pinia";

export const useNavStore = defineStore("nav", {
  state: () => {
    return {
      isNavOpen: false,
      isUserNavOpen: false,
    };
  },
  actions: {
    toggleNav() {
      this.isNavOpen = !this.isNavOpen;
      this.isUserNavOpen = false;
    },
    toggleUserNav() {
      this.isUserNavOpen = !this.isUserNavOpen;
      this.isNavOpen = false;
    },
  },
});
