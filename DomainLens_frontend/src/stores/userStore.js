import { defineStore } from 'pinia';
export const useUserStore = defineStore('user', {
  state: () => ({
    user: JSON.parse(localStorage.getItem('user')) || null, // Load user from localStorage
  }),
  getters: {
    isAuthenticated: (state) => !!state.user,
    getUser: (state) => state.user,
  },
  actions: {
    setUser(userData) {
      this.user = userData;
      localStorage.setItem('user', JSON.stringify(userData)); // Save user to localStorage
    },
    clearUser() {
      this.user = null;
      localStorage.removeItem('user'); // Remove user from localStorage
    },
  },
});