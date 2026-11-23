/**
 * main.ts
 *
 * Bootstraps Vuetify and other plugins then mounts the App`
 */

// Composables
import { createApp } from 'vue'

// Plugins
import { registerPlugins } from '@/plugins'
import router from '@/router'
import { currentUser } from '@/libs/user'

// Components
import App from './App.vue'

// Styles
import 'unfonts.css'

const app = createApp(App)

app.use(router)
router.beforeEach((to, from) => {
  if (to.matched.some(record => record.meta.requiresAuth) && !currentUser.value) {
    return '/login';
  } else {
    return true;
  }
});
registerPlugins(app)

app.mount('#app')
