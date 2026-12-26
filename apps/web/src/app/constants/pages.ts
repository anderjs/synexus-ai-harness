import { LayoutDashboard, ListChecks, Terminal, Settings2 } from 'lucide-vue-next'
export const pages = [
  {
    path: '/',
    name: 'Dashboard',
    icon: LayoutDashboard,
    component: () => import('@/modules/dashboard/Dashboard.vue'),
  },
  {
    path: '/tasks',
    name: 'Tasks',
    icon: ListChecks,
    component: () => import('@/modules/tasks/Tasks.vue'),
  },
  {
    path: '/executions',
    name: 'Executions',
    icon: Terminal,
    component: () => import('@/modules/executions/Executions.vue'),
  },
  {
    path: '/settings',
    name: 'Settings',
    icon: Settings2,
    component: () => import('@/modules/settings/Settings.vue'),
  },
]
