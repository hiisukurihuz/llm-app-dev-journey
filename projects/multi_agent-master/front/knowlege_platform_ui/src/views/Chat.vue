<template>
  <div class="chat-container">
    <div class="chat-box">
      <div class="messages" ref="messagesRef">
        <div v-if="messages.length === 0" class="empty-state">
          <el-icon :size="60" color="#30363d"><ChatDotRound /></el-icon>
          <p>开始您的提问，我将基于知识库为您解答。</p>
        </div>
        
        <div 
          v-for="(msg, index) in messages" 
          :key="index" 
          class="message-item"
          :class="msg.role"
        >
          <div class="avatar">
            <el-avatar :icon="msg.role === 'user' ? 'User' : 'Promotion'" :style="{ backgroundColor: msg.role === 'user' ? '#10b981' : '#06b6d4' }" />
          </div>
          <div class="content">
            <div class="bubble">
              <div v-if="msg.loading" class="typing-indicator">
                <span></span><span></span><span></span>
              </div>
              <div v-else v-html="formatContent(msg.content)"></div>
            </div>
          </div>
        </div>
      </div>
      
      <div class="input-area">
        <el-input
          v-model="input"
          placeholder="请输入您的问题..."
          :rows="3"
          type="textarea"
          resize="none"
          @keydown.enter.prevent="handleSend"
        />
        <el-button type="primary" class="send-btn" @click="handleSend" :loading="loading" :disabled="!input.trim()">
          <el-icon><Position /></el-icon> 发送
        </el-button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, nextTick } from 'vue'
import { queryKnowledge } from '@/api/knowledge'
import { User, Promotion, Position } from '@element-plus/icons-vue'
import { marked } from 'marked'

const input = ref('')
const loading = ref(false)
const messages = ref([])
const messagesRef = ref(null)

const scrollToBottom = () => {
  nextTick(() => {
    if (messagesRef.value) {
      messagesRef.value.scrollTop = messagesRef.value.scrollHeight
    }
  })
}

const formatContent = (text) => {
  // Use marked to parse markdown content into HTML
  return marked(text)
}

const handleSend = async () => {
  if (!input.value.trim() || loading.value) return
  
  const question = input.value
  input.value = ''
  
  // Add user message
  messages.value.push({
    role: 'user',
    content: question
  })
  scrollToBottom()
  
  // Add bot placeholder
  loading.value = true
  messages.value.push({
    role: 'assistant',
    content: '',
    loading: true
  })
  scrollToBottom()
  
  try {
    const res = await queryKnowledge({ question })
    // Update bot message
    const botMsg = messages.value[messages.value.length - 1]
    botMsg.loading = false
    botMsg.content = res.answer
  } catch (error) {
    const botMsg = messages.value[messages.value.length - 1]
    botMsg.loading = false
    botMsg.content = '抱歉，查询出错，请稍后重试。'
  } finally {
    loading.value = false
    scrollToBottom()
  }
}
</script>

<style lang="scss" scoped>
.chat-container {
  height: calc(100vh - 40px);
  display: flex;
  flex-direction: column;
}

.chat-box {
  flex: 1;
  background-color: rgba(255, 255, 255, 0.9);
  backdrop-filter: blur(10px);
  border: none;
  border-radius: 16px;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  box-shadow: 0 8px 32px rgba(0,0,0,0.1);
}

.messages {
  flex: 1;
  padding: 20px;
  overflow-y: auto;
  
  .empty-state {
    height: 100%;
    display: flex;
    flex-direction: column;
    justify-content: center;
    align-items: center;
    color: #64748b;
    
    p {
      margin-top: 20px;
      font-size: 16px;
    }
  }
}

.message-item {
  display: flex;
  margin-bottom: 20px;
  
  &.user {
    flex-direction: row-reverse;
    
    .content {
      align-items: flex-end;
      
      .bubble {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: #fff;
        border-top-right-radius: 0;
        box-shadow: 0 4px 12px rgba(102, 126, 234, 0.3);
      }
    }
    
    .avatar {
      margin-left: 10px;
      margin-right: 0;
    }
  }
  
  &.assistant {
    .content {
      align-items: flex-start;
      
      .bubble {
        background: linear-gradient(135deg, #f8fafc 0%, #e2e8f0 100%);
        color: #2d3748;
        border: 1px solid #cbd5e0;
        border-top-left-radius: 0;
        box-shadow: 0 2px 8px rgba(0,0,0,0.08);
      }
    }
    
    .avatar {
      margin-right: 10px;
    }
  }
}

.content {
  display: flex;
  flex-direction: column;
  max-width: 70%;
  
  .bubble {
    padding: 10px 15px;
    border-radius: 12px;
    line-height: 1.5;
    font-size: 14px;
    word-break: break-word;

    /* Markdown 样式适配 */
    :deep(p) {
      margin: 0 0 10px 0;
      &:last-child {
        margin-bottom: 0;
      }
    }

    :deep(a) {
      color: #58a6ff;
      text-decoration: none;
      &:hover {
        text-decoration: underline;
      }
    }
    
    :deep(ul), :deep(ol) {
      padding-left: 20px;
      margin: 5px 0;
    }
    
    :deep(code) {
      background-color: rgba(110, 118, 129, 0.4);
      padding: 0.2em 0.4em;
      border-radius: 6px;
      font-family: monospace;
    }
    
    :deep(pre) {
      background-color: #161b22;
      padding: 10px;
      border-radius: 6px;
      overflow-x: auto;
      
      code {
        background-color: transparent;
        padding: 0;
      }
    }
    
    :deep(img) {
      max-width: 100%;
      border-radius: 6px;
      margin: 10px 0;
    }
  }
}

.input-area {
  padding: 20px;
  background: linear-gradient(135deg, rgba(248, 250, 252, 0.9) 0%, rgba(226, 232, 240, 0.9) 100%);
  backdrop-filter: blur(10px);
  border-top: 1px solid #cbd5e0;
  display: flex;
  gap: 10px;
  align-items: flex-end;
  
  :deep(.el-textarea__inner) {
    background-color: #ffffff;
    border-color: #cbd5e1;
    color: #334155;
    box-shadow: none;
    border-radius: 12px;
    
    &:focus {
      border-color: #667eea;
      box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
    }
  }
  
  .send-btn {
    height: auto;
    padding: 10px 20px;
  }
}

.typing-indicator {
  span {
    display: inline-block;
    width: 6px;
    height: 6px;
    background-color: #8b949e;
    border-radius: 50%;
    margin: 0 2px;
    animation: bounce 1.4s infinite ease-in-out both;
    
    &:nth-child(1) { animation-delay: -0.32s; }
    &:nth-child(2) { animation-delay: -0.16s; }
  }
}

@keyframes bounce {
  0%, 80%, 100% { transform: scale(0); }
  40% { transform: scale(1); }
}
</style>
