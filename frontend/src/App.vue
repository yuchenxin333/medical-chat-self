<script setup>
import { ref, nextTick, watch } from 'vue'

const messages = ref([])
const inputText = ref('')
const isLoading = ref(false)
const errorMsg = ref('')
const chatBox = ref(null)
let controller = null

const API_URL = 'http://localhost:8000/api/chat'

const quickQuestions = [
  '高血压饮食要注意什么？',
  '布洛芬能空腹吃吗？',
  '感冒发烧什么时候需要去医院？',
]

watch([messages, isLoading], async () => {
  await nextTick()
  chatBox.value?.scrollTo({
    top: chatBox.value.scrollHeight,
    behavior: 'smooth',
  })
})

function clearChat() {
  if (isLoading.value) return
  messages.value = []
  errorMsg.value = ''
}

function stopGeneration() {
  if (controller) {
    controller.abort()
  }
}

async function sendMessage(customText) {
  const rawText =
    typeof customText === 'string' ? customText : inputText.value
  const text = rawText.trim()
  if (!text || isLoading.value) return

  errorMsg.value = ''
  const nextMessages = [...messages.value, { role: 'user', content: text }]
  messages.value = nextMessages
  if (typeof customText !== 'string') {
    inputText.value = ''
  }
  isLoading.value = true

  const payload = nextMessages.slice(-50)
  controller = new AbortController()

  try {
    const res = await fetch(API_URL, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ messages: payload }),
      signal: controller.signal,
    })

    const data = await res.json().catch(() => ({}))

    if (!res.ok) {
      if (res.status === 422 && Array.isArray(data.detail)) {
        throw new Error('请求格式有误（422），请检查输入内容。')
      }
      throw new Error(data.detail || `请求失败（状态码 ${res.status}）`)
    }

    messages.value = [
      ...nextMessages,
      { role: 'assistant', content: data.reply },
    ]
  } catch (err) {
    messages.value = nextMessages.slice(0, -1)
    inputText.value = text
    if (err.name !== 'AbortError') {
      const isNetworkError = ['Failed to fetch', 'Load failed'].includes(
        err.message
      )
      errorMsg.value = isNetworkError
        ? '无法连接后端，请确认后端已启动且已配置跨域（CORS）。'
        : err.message
    }
  } finally {
    controller = null
    isLoading.value = false
  }
}
</script>

<template>
  <div class="page">
    <header class="header">
      <div class="header-left">
        <h1>医疗 AI 助手</h1>
        <p>健康科普 · 预问诊引导 · 用药参考</p>
      </div>
      <button
        v-if="messages.length > 0"
        type="button"
        class="clear-btn"
        :disabled="isLoading"
        @click="clearChat"
      >
        清空对话
      </button>
    </header>

    <main class="chat-box" ref="chatBox">
      <div v-if="messages.length === 0" class="empty">
        <p class="welcome">你好！请问有什么健康问题想了解？</p>
        <div class="quick-list">
          <button
            v-for="q in quickQuestions"
            :key="q"
            type="button"
            class="quick-btn"
            :disabled="isLoading"
            @click="sendMessage(q)"
          >
            {{ q }}
          </button>
        </div>
      </div>

      <div
        v-for="(msg, index) in messages"
        :key="index"
        :class="['msg-row', msg.role]"
      >
        <div class="bubble">
          <div class="role-tag">
            {{ msg.role === 'user' ? '我' : 'AI 助手' }}
          </div>
          <div class="content">{{ msg.content }}</div>
        </div>
      </div>

      <div v-if="isLoading" class="loading">AI 正在思考中，请稍候...</div>
    </main>

    <div v-if="errorMsg" class="error-bar">
      {{ errorMsg }}
    </div>

    <form class="input-bar" @submit.prevent="sendMessage()">
      <input
        v-model="inputText"
        type="text"
        maxlength="4000"
        placeholder="请输入你的健康问题，按回车或点击发送..."
        :disabled="isLoading"
      />
      <button
        v-if="isLoading"
        type="button"
        class="stop-btn"
        @click="stopGeneration"
      >
        停止
      </button>
      <button
        v-else
        type="submit"
        class="send-btn"
        :disabled="!inputText.trim()"
      >
        发送
      </button>
    </form>

    <footer class="disclaimer">
      免责声明：本工具仅提供健康科普信息，不构成诊断或治疗建议；如有不适请及时就医。
    </footer>
  </div>
</template>

<style scoped>
.page {
  max-width: 780px;
  margin: 0 auto;
  height: 100vh;
  display: flex;
  flex-direction: column;
  padding: 16px 20px;
  box-sizing: border-box;
  text-align: left;
  font-family: -apple-system, BlinkMacSystemFont, 'PingFang SC', sans-serif;
}
.header {
  position: relative;
  text-align: center;
  padding-bottom: 12px;
  border-bottom: 1px solid #e5e7eb;
}
.header-left h1 {
  margin: 0;
  font-size: 20px;
  color: #111827;
}
.header-left p {
  margin: 4px 0 0;
  font-size: 13px;
  color: #6b7280;
}
.clear-btn {
  position: absolute;
  right: 0;
  top: 50%;
  transform: translateY(-50%);
  padding: 6px 12px;
  font-size: 13px;
  color: #4b5563;
  background: #f3f4f6;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  cursor: pointer;
}
.clear-btn:hover:not(:disabled) {
  background: #e5e7eb;
}
.clear-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
.chat-box {
  flex: 1;
  overflow-y: auto;
  padding: 18px 4px;
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.empty {
  text-align: center;
  margin-top: 64px;
}
.welcome {
  color: #4b5563;
  font-size: 15px;
  margin-bottom: 18px;
}
.quick-list {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 10px;
}
.quick-btn {
  padding: 8px 14px;
  font-size: 13px;
  color: #2563eb;
  background: #eff6ff;
  border: 1px solid #bfdbfe;
  border-radius: 999px;
  cursor: pointer;
}
.quick-btn:hover:not(:disabled) {
  background: #dbeafe;
}
.msg-row {
  display: flex;
}
.msg-row.user {
  justify-content: flex-end;
}
.msg-row.assistant {
  justify-content: flex-start;
}
.bubble {
  max-width: 78%;
  padding: 10px 14px;
  border-radius: 12px;
  line-height: 1.6;
  text-align: left;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}
.user .bubble {
  background: #2563eb;
  color: #ffffff;
}
.assistant .bubble {
  background: #f9fafb;
  color: #111827;
  border: 1px solid #e5e7eb;
}
.role-tag {
  font-size: 11px;
  opacity: 0.7;
  margin-bottom: 4px;
}
.loading {
  font-size: 13px;
  color: #6b7280;
}
.error-bar {
  background: #fef2f2;
  color: #dc2626;
  border: 1px solid #fecaca;
  padding: 8px 12px;
  border-radius: 8px;
  font-size: 13px;
  margin-bottom: 8px;
}
.input-bar {
  display: flex;
  gap: 8px;
  padding-top: 8px;
}
.input-bar input {
  flex: 1;
  padding: 10px 12px;
  border: 1px solid #d1d5db;
  border-radius: 8px;
  font-size: 14px;
}
.send-btn {
  padding: 10px 20px;
  background: #2563eb;
  color: #ffffff;
  border: none;
  border-radius: 8px;
  cursor: pointer;
  font-size: 14px;
}
.send-btn:disabled {
  background: #93c5fd;
  cursor: not-allowed;
}
.stop-btn {
  padding: 10px 20px;
  background: #ef4444;
  color: #ffffff;
  border: none;
  border-radius: 8px;
  cursor: pointer;
  font-size: 14px;
}
.stop-btn:hover {
  background: #dc2626;
}
.disclaimer {
  margin-top: 10px;
  text-align: center;
  font-size: 12px;
  color: #9ca3af;
}
</style>
