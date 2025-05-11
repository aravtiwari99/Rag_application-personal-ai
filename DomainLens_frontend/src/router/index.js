import { createRouter, createWebHistory } from 'vue-router';
import SignUpPage from '../components/sign_up_page.vue';
import LoginPage from '../components/log_in_page.vue';
import ChatBox from '../components/ChatBox.vue';
import OtherUserPage from '../components/other_user_page.vue';
import ManagerPage from '../components/ManagerPage.vue';

const routes = [
  { path: '/', redirect: '/signup' },
  { path: '/signup', component: SignUpPage },
  { path: '/login', component: LoginPage },
  { path: '/chat', component: ChatBox },
  { path: '/other-user', component: OtherUserPage },
  { path: '/manager', component: ManagerPage },
];

const router = createRouter({
  history: createWebHistory(),
  routes,
});

export default router;