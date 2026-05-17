<template>
  <div class="page">
    <div class="test-header card" style="margin-bottom:20px;">
      <div class="test-info">
        <h2>模拟测试 - {{ folderName }}</h2>
        <div class="test-stats-bar">
          <div class="test-stat">
            <span class="stat-value">{{ elapsedText }}</span>
            <span class="stat-label">计时</span>
          </div>
          <div class="test-stat">
            <span class="stat-value">{{ answeredCount }}/{{ questions.length }}</span>
            <span class="stat-label">已答</span>
          </div>
          <div class="test-stat">
            <span class="stat-value">{{ correctCount }}</span>
            <span class="stat-label">正确</span>
          </div>
          <div class="test-stat">
            <span class="stat-value">{{ wrongCount }}</span>
            <span class="stat-label">错误</span>
          </div>
        </div>
        <button class="btn btn-error" @click="endTest">结束考试</button>
      </div>

      <!-- Question grid -->
      <div class="grid-2d" style="margin-top:16px;">
        <div
          v-for="(q, idx) in questions"
          :key="q.id"
          class="grid-item"
          :class="{
            done: answers[q.id] !== undefined,
            ['correct']: answers[q.id] === true,
            ['wrong']: answers[q.id] === false,
          }"
          @click="currentIdx = idx"
        >
          {{ idx + 1 }}
        </div>
      </div>
    </div>

    <!-- Current question -->
    <div class="card" v-if="currentQuestion">
      <div class="q-header">
        <span class="badge" :class="currentQuestion.question_type === 'choice' ? 'badge-primary' : 'badge-muted'">
          {{ currentQuestion.question_type === 'choice' ? '选择题' : '文本题' }}
        </span>
        <span class="q-number">第 {{ currentIdx + 1 }} / {{ questions.length }} 题</span>
      </div>

      <div class="q-text prose">{{ currentQuestion.question_text }}</div>

      <!-- Options for choice questions -->
      <div v-if="currentQuestion.question_type === 'choice' && parsedOptions.length" class="q-options">
        <div
          v-for="(opt, optIdx) in parsedOptions"
          :key="optIdx"
          class="option-item"
          :class="{
            selected: userAnswers[currentQuestion.id] === optIdx,
            correct: hasChecked && currentQuestion.answer && matchesAnswer(optIdx),
            wrong: hasChecked && userAnswers[currentQuestion.id] === optIdx && !matchesAnswer(optIdx),
          }"
          @click="selectOption(optIdx)"
        >
          <span class="option-label">{{ opt.label || String.fromCharCode(65 + optIdx) }}</span>
          <span class="option-text">{{ opt.text }}</span>
        </div>
      </div>

      <!-- Text answer input -->
      <div v-if="currentQuestion.question_type === 'text'" class="q-text-input" style="margin-top:16px;">
        <textarea
          v-model="userAnswers[currentQuestion.id]"
          class="input"
          rows="3"
          placeholder="输入你的答案..."
          @input="onAnswerInput(currentQuestion.id)"
        ></textarea>
      </div>

      <!-- After marking, show answer for choice questions -->
      <div v-if="hasChecked && currentQuestion.question_type === 'choice' && currentQuestion.answer" class="q-answer card" style="margin-top:16px;background:var(--bg);border-color:var(--success);">
        <div style="font-weight:600;color:var(--success);margin-bottom:4px;">正确答案</div>
        <div class="prose">{{ currentQuestion.answer }}</div>
      </div>

      <!-- Mark button for choice (only show after selecting) -->
      <div v-if="currentQuestion.question_type === 'choice' && userAnswers[currentQuestion.id] !== undefined && !checkedQuestions[currentQuestion.id]" style="margin-top:12px;">
        <button class="btn btn-primary" @click="checkChoiceAnswer">确定</button>
      </div>

      <div class="nav-bar" style="margin-top:20px;">
        <button class="btn btn-outline" @click="currentIdx--" :disabled="currentIdx <= 0">⬅ 上一题</button>
        <button class="btn btn-outline" @click="currentIdx++" :disabled="currentIdx >= questions.length - 1">下一题 ➡</button>
      </div>
    </div>

    <!-- End test modal -->
    <div v-if="showEndModal" class="modal-overlay">
      <div class="modal">
        <h3>考试结束</h3>
        <div class="test-result" style="margin:16px 0;">
          <div class="result-stat">
            <div>用时</div>
            <div style="font-size:24px;font-weight:700;">{{ elapsedText }}</div>
          </div>
          <div class="result-stat">
            <div>总题数</div>
            <div style="font-size:24px;font-weight:700;">{{ questions.length }}</div>
          </div>
          <div class="result-stat">
            <div>正确</div>
            <div style="font-size:24px;font-weight:700;color:var(--success)">{{ correctCount }}</div>
          </div>
          <div class="result-stat">
            <div>错误</div>
            <div style="font-size:24px;font-weight:700;color:var(--error)">{{ wrongCount }}</div>
          </div>
          <div class="result-stat">
            <div>正确率</div>
            <div style="font-size:24px;font-weight:700;color:var(--primary-light)">{{ accuracy }}%</div>
          </div>
        </div>
        <div class="modal-actions">
          <button class="btn btn-primary" @click="$router.push(`/folder/${folderId}`)">返回题库</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../api/index.js'

const route = useRoute()
const router = useRouter()
const folderId = computed(() => parseInt(route.params.folderId))

const folderName = ref('')
const questions = ref([])
const currentIdx = ref(0)
const userAnswers = ref({})  // question_id -> answer (text or option index)
const checkedQuestions = ref({})  // question_id -> boolean (for choice)
const hasChecked = ref(false)
const showEndModal = ref(false)

// Timer
const startTime = ref(Date.now())
const elapsed = ref(0)
let timerInterval = null

const currentQuestion = computed(() => questions.value[currentIdx.value] || null)

const parsedOptions = computed(() => {
  if (!currentQuestion.value?.options) return []
  try {
    return JSON.parse(currentQuestion.value.options)
  } catch {
    return []
  }
})

const answeredCount = computed(() => Object.keys(userAnswers.value).length)

const correctCount = computed(() => {
  return questions.value.filter(q => {
    const ans = userAnswers.value[q.id]
    if (ans === undefined) return false
    if (q.question_type === 'choice' && q.answer) {
      return matchesAnswerStr(ans, q.answer)
    }
    return false  // text questions not auto-graded
  }).length
})

const wrongCount = computed(() => {
  return questions.value.filter(q => {
    const ans = userAnswers.value[q.id]
    if (ans === undefined) return false
    if (q.question_type === 'choice' && q.answer) {
      return !matchesAnswerStr(ans, q.answer)
    }
    return false
  }).length
})

const accuracy = computed(() => {
  const total = correctCount.value + wrongCount.value
  if (total === 0) return 0
  return Math.round((correctCount.value / total) * 100)
})

const elapsedText = computed(() => {
  const sec = Math.floor(elapsed.value / 1000)
  const min = Math.floor(sec / 60)
  const s = sec % 60
  return `${min.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}`
})

function matchesAnswerStr(optionIdx, answer) {
  // Compare option index with answer (could be letter like "A" or text)
  const letter = String.fromCharCode(65 + parseInt(optionIdx))
  return answer.toUpperCase().includes(letter) || answer.includes(optionIdx.toString())
}

function matchesAnswer(optIdx) {
  if (!currentQuestion.value?.answer) return false
  return matchesAnswerStr(optIdx, currentQuestion.value.answer)
}

function selectOption(idx) {
  userAnswers.value[currentQuestion.value.id] = idx
}

function checkChoiceAnswer() {
  const qid = currentQuestion.value.id
  checkedQuestions.value[qid] = true
  hasChecked.value = true
  // Record practice
  const isCorrect = matchesAnswer(userAnswers.value[qid])
  api.recordPractice({
    question_id: qid,
    result: isCorrect ? 'correct' : 'wrong',
    is_test_mode: true,
  }).catch(() => {})
}

function onAnswerInput(qid) {
  // Only for text answers - record when they finish typing
}

async function load() {
  try {
    const f = await api.getFolder(folderId.value)
    folderName.value = f.name
  } catch (e) {
    folderName.value = '测试'
  }
  questions.value = await api.getQuestions(folderId.value)
}

async function endTest() {
  showEndModal.value = true
  if (timerInterval) clearInterval(timerInterval)
}

onMounted(() => {
  load()
  timerInterval = setInterval(() => {
    elapsed.value = Date.now() - startTime.value
  }, 1000)
})

onUnmounted(() => {
  if (timerInterval) clearInterval(timerInterval)
})
</script>

<style scoped>
.test-info {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}
.test-info h2 {
  font-size: 20px;
}
.test-stats-bar {
  display: flex;
  gap: 24px;
}
.test-stat {
  text-align: center;
}
.test-stat .stat-value {
  display: block;
  font-size: 22px;
  font-weight: 700;
  color: var(--primary-light);
}
.test-stat .stat-label {
  font-size: 12px;
  color: var(--text-muted);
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
  margin-bottom: 16px;
  white-space: pre-wrap;
}
.q-options {
  display: flex;
  flex-direction: column;
  gap: 8px;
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
.option-item.correct {
  border-color: var(--success);
  background: rgba(34, 197, 94, 0.1);
}
.option-item.wrong {
  border-color: var(--error);
  background: rgba(239, 68, 68, 0.1);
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
.grid-item.correct { background: var(--success); border-color: var(--success); color: white; }
.grid-item.wrong { background: var(--error); border-color: var(--error); color: white; }
.nav-bar {
  display: flex;
  justify-content: center;
  gap: 12px;
}
.test-result {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  gap: 12px;
  text-align: center;
}
.result-stat {
  padding: 12px;
  background: var(--bg);
  border-radius: var(--radius);
  font-size: 14px;
  color: var(--text-secondary);
}
</style>