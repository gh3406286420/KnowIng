import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/',
    name: 'FolderList',
    component: () => import('../views/FolderList.vue'),
  },
  {
    path: '/folder/:id',
    name: 'FolderDetail',
    component: () => import('../views/FolderDetail.vue'),
    props: true,
  },
  {
    path: '/folder/:folderId/question/:questionId',
    name: 'QuestionPractice',
    component: () => import('../views/QuestionPractice.vue'),
    props: true,
  },
  {
    path: '/test/:folderId',
    name: 'TestMode',
    component: () => import('../views/TestMode.vue'),
    props: true,
  },
  {
    path: '/collection',
    name: 'CollectionView',
    component: () => import('../views/CollectionView.vue'),
  },
  {
    path: '/extract',
    name: 'AIExtract',
    component: () => import('../views/AIExtract.vue'),
  },
  {
    path: '/query',
    name: 'AIQuery',
    component: () => import('../views/AIQuery.vue'),
  },
  {
    path: '/settings',
    name: 'Settings',
    component: () => import('../views/Settings.vue'),
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

export default router