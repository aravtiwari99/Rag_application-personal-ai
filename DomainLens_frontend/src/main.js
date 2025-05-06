import './assets/main.css'

import { createApp } from 'vue';
import App from './App.vue';
import router from './router';

const app = createApp(App);

// Use the router for navigation
app.use(router);

app.mount('#app');
