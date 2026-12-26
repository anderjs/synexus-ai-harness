import { createRouter, createWebHistory } from 'vue-router'
import { pages } from './constants/pages'
export const router = createRouter({
  history: createWebHistory(),
  routes: [
    ...pages,
    {
      path: '/executions/:id',
      name: 'Execution',
      component: () => import('@/modules/executions/Detail.vue'),
    },
  ],
})
