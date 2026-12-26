import { createApp } from 'vue'
import { createPinia } from 'pinia'
import { VueQueryPlugin } from '@tanstack/vue-query'
import { router } from './app/router'
import App from './App.vue'
import './app/styles.css'
createApp(App)
  .use(createPinia())
  .use(VueQueryPlugin, { queryClientConfig: { defaultOptions: { mutations: { retry: false } } } })
  .use(router)
  .mount('#app')
