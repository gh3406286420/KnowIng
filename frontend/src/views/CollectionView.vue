<template>
  <div class="page">
    <div class="page-header">
      <h1 class="page-title">⭐ 收藏题库</h1>
    </div>

    <div class="collection-layout">
      <!-- Level 0 (零级收藏/置顶收藏) -->
      <div class="card" style="margin-bottom:20px;">
        <div class="level-header">
          <h3>📌 置顶收藏（永不降级）</h3>
          <span class="badge badge-primary">{{ level0Questions.length }} 题</span>
        </div>
        <div v-if="level0Questions.length" class="grid-2d" style="margin-top:12px;">
          <div
            v-for="(q, idx) in level0Questions"
            :key="q.id"
            class="grid-item"
            :class="{ active: currentQid === q.id }"
            @click="currentQid = q.id; showQuestion(q.id)"
          >
            {{ idx + 1 }}
          </div>
        </div>
        <div v-else class="empty-state" style="padding:24px;">
          <p>暂无置顶收藏题目，点击练习页的「置顶收藏」按钮添加</p>
        </div>
      </div>

      <!-- Level 1 -->
      <div class="card" style="margin-bottom:20px;">
        <div class="level-header">
          <h3>📂 一级收藏（错1次）</h3>
          <span class="badge badge-warning">{{ level1Questions.length }} 题</span>
        </div>
        <div v-if="level1Questions.length" class="grid-2d" style="margin-top:12px;">
          <div
            v-for="(q, idx) in level1Questions"
            :key="q.id"
            class="grid-item"
            :class="{ active: currentQid === q.id }"
            @click="currentQid = q.id; showQuestion(q.id)"
          >
            {{ idx + 1 }}
          </div>
        </div>
        <div v-else class="empty-state" style="padding:24px;">
          <p>暂无一级收藏题目</p>
        </div>
      </div>

      <!-- Level 2 -->
      <div class="card" style="margin-bottom:20px;">
        <div class="level-header">
          <h3>📂 二级收藏（错2次）</h3>
          <span class="badge badge-error">{{ level2Questions.length }} 题</span>
        </div>
        <div v-if="level2Questions.length" class="grid-2d" style="margin-top:12px;">
          <div
            v-for="(q, idx) in level2Questions"
            :key="q.id"
            class="grid-item"
            :class="{ active: currentQid === q.id }"
            @click="currentQid = q.id; showQuestion(q.id)"
          >
            {{ idx + 1 }}
          </div>
        </div>
        <div v-else class="empty-state" style="padding:24px;">
          <p>暂无二级收藏题目</p>
        </div>
      </div>
    </div>

    <!-- Question practice area -->
    <div v-if="currentQuestion" class="card">
      <div class="q-header">
        <span class="badge" :class="currentQuestion.question_type === 'choice' ? 'badge-primary' : 'badge-muted'">
          {{ currentQuestion.question_type === 'choice' ? '选择题' : '文本题' }}
        </span>
        <span class="badge" :class="currentQuestion.collection_level === 1 ? 'badge-warning' : currentQuestion.collection_level === 2 ? 'badge-error' : 'badge-primary'">
          {{ currentQuestion.collection_level === 1 ? '一级收藏' : currentQuestion.collection_level === 2 ? '二级收藏' : '置顶收藏' }}
        </span>
      </div>

      <div class="q-text prose">{{ currentQuestion.question_text }}</div>

      <div class="q-answer-area">
        <button v-if="!showAnswer" class="btn btn-outline" @click="showAnswer = true">👁️ 查看答案</button>
        <div v-else>
          <div class="q-answer card" style="margin-top:16px;background:var(--bg);border-color:var(--primary);">
            <div style="font-weight:600;color:var(--primary-light);margin-bottom:8px;">参考答案</div>
            <div class="prose" v-html="renderMarkdown(currentQuestion.answer || '暂无参考答案')"></div>
          </div>
          <div class="know-buttons" style="margin-top:16px;">
            <button class="btn btn-success btn-lg" @click="markKnow(true)">✅ 会了（上移）</button>
            <button class="btn btn-error btn-lg" @click="markKnow(false)">❌ 不会（下移）</button>
          </div>
        </div>
      </div>
    </div>

    <div v-else class="empty-state" style="padding:48px;">
      <div class="icon">⭐</div>
      <p>从刷题界面收藏题目后，会出现在这里</p>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api/index.js'
import { renderMarkdown } from '../utils/markdown.js'

const router = useRouter()
const allQuestions = ref([])
const currentQid = ref(null)
const currentQuestion = ref(null)
const showAnswer = ref(false)

const level0Questions = computed(() =>
  allQuestions.value.filter(q => q.collection_level === 3)
)
const level1Questions = computed(() =>
  allQuestions.value.filter(q => q.collection_level === 1)
)
const level2Questions = computed(() =>
  allQuestions.value.filter(q => q.collection_level === 2)
)

async function loadCollection() {
  // Get all folders, find questions with collection_level > 0
  const folders = await api.getAllFolders()
  const all = []
  async function collectFromFolders(foldersList) {
    for (const f of foldersList) {
      try {
        const qs = await api.getQuestions(f.id)
        all.push(...qs)
      } catch (e) { /* skip */ }
      if (f.children) {
        await collectFromFolders(f.children)
      }
    }
  }
  await collectFromFolders(folders)
  allQuestions.value = all.filter(q => q.collection_level > 0)
}

async function showQuestion(qid) {
  try {
    currentQuestion.value = await api.getQuestion(qid)
  } catch (e) {
    currentQuestion.value = null
  }
  showAnswer.value = false
}

async function markKnow(knows) {
  if (!currentQuestion.value) return
  const isZeroLevel = currentQuestion.value.collection_level === 3
  try {
    await api.markQuestion(currentQuestion.value.id, knows)
    await api.recordPractice({
      question_id: currentQuestion.value.id,
      result: knows ? 'correct' : 'wrong',
    })
    await loadCollection()
    // For zero-level favorites, keep showing the question after marking
    if (isZeroLevel) {
      currentQuestion.value = await api.getQuestion(currentQuestion.value.id)
    } else {
      currentQuestion.value = null
    }
  } catch (e) {
    console.error(e)
  }
}

onMounted(loadCollection)
</script>

<style scoped>
.level-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.level-header h3 {
  font-size: 16px;
}
.q-header {
  display: flex;
  gap: 8px;
  margin-bottom: 16px;
}
.q-text {
  font-size: 17px;
  line-height: 1.8;
  margin-bottom: 20px;
  white-space: pre-wrap;
}
.know-buttons {
  display: flex;
  gap: 16px;
}
</style>