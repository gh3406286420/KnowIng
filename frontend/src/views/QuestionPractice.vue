<template>
  <div class="page">
    <div class="page-header">
      <div class="breadcrumb">
        <a @click="$router.push('/')" style="cursor:pointer;color:var(--text-secondary)">题库</a>
        <span style="color:var(--text-muted);margin:0 8px">/</span>
        <a @click="$router.push(`/folder/${folderId}`)" style="cursor:pointer;color:var(--text-secondary)">{{ folderName }}</a>
        <span style="color:var(--text-muted);margin:0 8px">/</span>
        <span>第 {{ currentIndex }} 题</span>
      </div>
      <div class="header-actions">
        <button class="btn btn-outline btn-sm" @click="showEditModal = true">✏️ 编辑</button>
        <button class="btn btn-outline btn-sm" @click="askAI" :disabled="aiLoading">
          🤖 问AI {{ aiLoading ? '...' : '' }}
        </button>
        <button class="btn btn-outline btn-sm" @click="toggleCollect">
          {{ isCollected ? '⭐ 已收藏' : '☆ 收藏' }}
        </button>
        <button class="btn btn-outline btn-sm" @click="toggleFavorite">
          {{ isFavorited ? '❤️ 已置顶' : '🤍 置顶收藏' }}
        </button>
      </div>
    </div>

    <!-- Question display -->
    <div class="question-area card">
      <div class="q-header">
        <span class="badge" :class="question?.question_type === 'choice' ? 'badge-primary' : 'badge-muted'">
          {{ question?.question_type === 'choice' ? '选择题' : '文本题' }}
        </span>
        <span class="q-number">第 {{ currentIndex }} / {{ totalCount }} 题</span>
      </div>

      <div class="q-text prose">
        {{ question?.question_text }}
      </div>

      <!-- Options for choice questions -->
      <div v-if="question?.question_type === 'choice' && parsedOptions.length" class="q-options">
        <div
          v-for="(opt, idx) in parsedOptions"
          :key="idx"
          class="option-item"
          :class="{ selected: selectedOption === idx }"
          @click="selectedOption = idx"
        >
          <span class="option-label">{{ opt.label || String.fromCharCode(65 + idx) }}</span>
          <span class="option-text">{{ opt.text }}</span>
        </div>
      </div>

      <!-- Answer reveal -->
      <div class="q-answer-area">
        <button
          v-if="!showAnswer"
          class="btn btn-outline"
          @click="showAnswer = true"
        >
          👁️ 查看答案
        </button>
        <div v-else class="q-answer card" style="margin-top:16px;background:var(--bg);border-color:var(--primary);">
          <div style="font-weight:600;color:var(--primary-light);margin-bottom:8px;">参考答案</div>
          <div class="prose" v-html="renderMarkdown(question?.answer || '暂无参考答案')"></div>
          <div v-if="question?.explanation" style="margin-top:12px;">
            <div style="font-weight:600;color:var(--text-secondary);margin-bottom:4px;">解析</div>
            <div class="prose" style="color:var(--text-secondary)" v-html="renderMarkdown(question.explanation)"></div>
          </div>

          <!-- Know/Don't know buttons for collection -->
          <div class="know-buttons" v-if="showAnswer">
            <button class="btn btn-success" @click="markKnow(true)">✅ 会了</button>
            <button class="btn btn-error" @click="markKnow(false)">❌ 不会</button>
          </div>
        </div>
      </div>

      <!-- AI answer -->
      <div v-if="aiAnswer" class="ai-answer card" style="margin-top:16px;border-color:var(--warning);">
        <div style="font-weight:600;color:var(--warning);margin-bottom:8px;">🤖 AI 回答</div>
        <div class="prose markdown-body" v-html="renderMarkdown(aiAnswer)"></div>
      </div>
    </div>

    <!-- Navigation -->
    <div class="nav-bar">
      <button class="btn btn-outline" @click="goPrev" :disabled="currentIdx <= 0">⬅ 上一题</button>
      <button class="btn btn-outline" @click="$router.push(`/folder/${folderId}`)">📋 题号列表</button>
      <button class="btn btn-outline" @click="goNext" :disabled="currentIdx >= totalCount - 1">下一题 ➡</button>
    </div>

    <!-- Edit modal -->
    <div v-if="showEditModal" class="modal-overlay" @click.self="showEditModal = false">
      <div class="modal" style="max-width:700px">
        <h3>编辑题目</h3>
        <div class="form-group">
          <label>题目内容</label>
          <textarea v-model="editForm.text" class="input" rows="3"></textarea>
        </div>
        <div v-if="question?.question_type === 'choice'" class="form-group">
          <label>选项（JSON）</label>
          <textarea v-model="editForm.options" class="input" rows="4"></textarea>
        </div>
        <div class="form-group">
          <label>答案</label>
          <textarea v-model="editForm.answer" class="input" rows="2"></textarea>
        </div>
        <div class="form-group">
          <label>解析</label>
          <textarea v-model="editForm.explanation" class="input" rows="2"></textarea>
        </div>
        <div class="modal-actions">
          <button class="btn btn-error" @click="deleteCurrent">删除此题</button>
          <div style="flex:1"></div>
          <button class="btn btn-outline" @click="showEditModal = false">取消</button>
          <button class="btn btn-primary" @click="saveEdit">保存</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../api/index.js'
import { renderMarkdown } from '../utils/markdown.js'

const route = useRoute()
const router = useRouter()
const folderId = computed(() => parseInt(route.params.folderId))
const questionId = computed(() => parseInt(route.params.questionId))

const folderName = ref('')
const questions = ref([])
const question = ref(null)
const currentIndex = computed(() => {
  const idx = questions.value.findIndex(q => q.id === questionId.value)
  return idx >= 0 ? idx + 1 : '?'
})
const currentIdx = computed(() => {
  return questions.value.findIndex(q => q.id === questionId.value)
})
const totalCount = computed(() => questions.value.length)

const showAnswer = ref(false)
const selectedOption = ref(null)
const aiAnswer = ref('')
const aiLoading = ref(false)
const showEditModal = ref(false)

const editForm = ref({ text: '', options: '', answer: '', explanation: '' })

const parsedOptions = computed(() => {
  if (!question.value?.options) return []
  try {
    return JSON.parse(question.value.options)
  } catch {
    return []
  }
})

const isCollected = computed(() => question.value?.collection_level > 0 && question.value?.collection_level < 3)
const isFavorited = computed(() => question.value?.collection_level === 3)

async function load() {
  questions.value = await api.getQuestions(folderId.value)
  await loadQuestion()
  try {
    const f = await api.getFolder(folderId.value)
    folderName.value = f.name
  } catch (e) {
    folderName.value = '文件夹'
  }
}

async function loadQuestion() {
  try {
    question.value = await api.getQuestion(questionId.value)
  } catch (e) {
    question.value = null
  }
  showAnswer.value = false
  selectedOption.value = null
  aiAnswer.value = ''
  if (question.value) {
    editForm.value = {
      text: question.value.question_text,
      options: question.value.options || '',
      answer: question.value.answer || '',
      explanation: question.value.explanation || '',
    }
  }
}

function goPrev() {
  const idx = currentIdx.value
  if (idx > 0) {
    router.push(`/folder/${folderId.value}/question/${questions.value[idx - 1].id}`)
  }
}

function goNext() {
  const idx = currentIdx.value
  if (idx < totalCount.value - 1) {
    router.push(`/folder/${folderId.value}/question/${questions.value[idx + 1].id}`)
  }
}

async function markKnow(knows) {
  try {
    await api.markQuestion(questionId.value, knows)
    await api.recordPractice({
      question_id: questionId.value,
      result: knows ? 'correct' : 'wrong',
    })
    await load()
    // Auto-jump to next question after marking correct
    if (knows && currentIdx.value < totalCount.value - 1) {
      goNext()
    }
  } catch (e) {
    console.error(e)
  }
}

async function askAI() {
  aiLoading.value = true
  aiAnswer.value = ''
  try {
    await api.aiAskQuestionStream(
      questionId.value,
      (chunk) => {
        aiAnswer.value += chunk
      },
      () => {
        aiLoading.value = false
      },
      (err) => {
        aiAnswer.value = '请求失败：' + err
        aiLoading.value = false
      }
    )
  } catch (e) {
    aiAnswer.value = '请求失败：' + e.message
    aiLoading.value = false
  }
}

async function toggleCollect() {
  try {
    if (isCollected.value) {
      await api.uncollectQuestion(questionId.value)
    } else {
      await api.collectQuestion(questionId.value)
    }
    await loadQuestion()
  } catch (e) {
    console.error(e)
  }
}

async function toggleFavorite() {
  try {
    if (isFavorited.value) {
      await api.unfavoriteQuestion(questionId.value)
    } else {
      await api.favoriteQuestion(questionId.value)
    }
    await loadQuestion()
  } catch (e) {
    console.error(e)
  }
}

async function saveEdit() {
  try {
    await api.updateQuestion(questionId.value, {
      question_text: editForm.value.text,
      options: editForm.value.options || null,
      answer: editForm.value.answer || null,
      explanation: editForm.value.explanation || null,
    })
    showEditModal.value = false
    await loadQuestion()
  } catch (e) {
    alert('保存失败：' + e.message)
  }
}

async function deleteCurrent() {
  if (!confirm('确定删除此题？')) return
  await api.deleteQuestion(questionId.value)
  showEditModal.value = false
  const idx = currentIdx.value
  if (questions.value.length <= 1) {
    router.push(`/folder/${folderId.value}`)
  } else if (idx >= questions.value.length - 1) {
    router.push(`/folder/${folderId.value}/question/${questions.value[idx - 1].id}`)
  } else {
    router.push(`/folder/${folderId.value}/question/${questions.value[idx + 1].id}`)
  }
}

watch(questionId, () => {
  load()
})

onMounted(load)
</script>

<style scoped>
.page-header {
  flex-wrap: wrap;
  gap: 8px;
}
.breadcrumb {
  font-size: 14px;
}
.header-actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}
.question-area {
  margin-bottom: 20px;
}
.q-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}
.q-number {
  font-size: 14px;
  color: var(--text-muted);
}
.q-text {
  font-size: 17px;
  line-height: 1.8;
  margin-bottom: 20px;
  white-space: pre-wrap;
}
.q-options {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-bottom: 20px;
}
.option-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 16px;
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  cursor: pointer;
  transition: all 0.2s;
}
.option-item:hover {
  border-color: var(--primary-light);
}
.option-item.selected {
  border-color: var(--primary);
  background: rgba(79, 70, 229, 0.1);
}
.option-label {
  width: 28px;
  height: 28px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  background: var(--bg-card);
  font-weight: 600;
  font-size: 13px;
  flex-shrink: 0;
}
.option-item.selected .option-label {
  background: var(--primary);
  color: white;
}
.know-buttons {
  display: flex;
  gap: 12px;
  margin-top: 16px;
}
.nav-bar {
  display: flex;
  justify-content: center;
  gap: 12px;
  flex-wrap: wrap;
}
.form-group {
  margin-bottom: 12px;
}
.form-group label {
  display: block;
  font-size: 13px;
  color: var(--text-secondary);
  margin-bottom: 4px;
  font-weight: 500;
}
</style>