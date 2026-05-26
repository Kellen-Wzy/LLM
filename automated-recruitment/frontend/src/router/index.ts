import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      name: 'Upload',
      component: () => import('../pages/UploadPage.vue')
    },
    {
      path: '/task/:id',
      name: 'TaskProgress',
      component: () => import('../pages/TaskProgressPage.vue')
    },
    {
      path: '/results/:id',
      name: 'Results',
      component: () => import('../pages/ResultsPage.vue')
    },
    {
      path: '/detail/:taskId/:resumeId',
      name: 'Detail',
      component: () => import('../pages/DetailPage.vue')
    },
    {
      path: '/history',
      name: 'History',
      component: () => import('../pages/HistoryPage.vue')
    }
  ]
})

export default router
