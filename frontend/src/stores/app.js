import { reactive } from 'vue'

export const store = reactive({
  stats: {
    totalQuestions: 0,
    totalPracticed: 0,
    todayCount: 0,
    masteredCount: 0,
    collectionCount: 0,
  },
  heatmapData: {},
  settings: {
    apiKey: '',
    modelName: 'gpt-3.5-turbo',
    apiUrl: 'https://api.openai.com/v1',
    webSearchEnabled: false,
  },
  sidebarCollapsed: false,
  theme: 'dark',
})