<template>
  <div class="knowledge-container">
    <div class="page-header">
      <h2>知识库管理</h2>
      <p class="subtitle">Upload and manage your knowledge base documents</p>
    </div>

    <el-card class="upload-card">
      <template #header>
        <div class="card-header">
          <span>文件上传</span>
        </div>
      </template>
      <div class="upload-area">
        <el-upload
          class="upload-demo"
          drag
          action=""
          :http-request="handleUpload"
          multiple
          :show-file-list="false"
        >
          <el-icon class="el-icon--upload"><upload-filled /></el-icon>
          <div class="el-upload__text">
            Drop file here or <em>click to upload</em>
          </div>
          <template #tip>
            <div class="el-upload__tip">
              Supported files: .txt, .md (if supported by backend)
            </div>
          </template>
        </el-upload>
      </div>
    </el-card>

    <div v-if="uploadHistory.length > 0" class="history-section">
      <h3>上传记录</h3>
      <el-table :data="uploadHistory" style="width: 100%" :row-class-name="tableRowClassName">
        <el-table-column prop="fileName" label="文件名" width="280" />
        <el-table-column prop="chunks" label="新增切片数" width="150" align="center" />
        <el-table-column prop="status" label="状态" width="120">
          <template #default="scope">
            <el-tag :type="scope.row.status === 'success' ? 'success' : 'danger'">
              {{ scope.row.status }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="message" label="信息" />
        <el-table-column prop="time" label="时间" width="180" />
      </el-table>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { UploadFilled } from '@element-plus/icons-vue'
import { uploadFile } from '@/api/knowledge'
import { ElMessage } from 'element-plus'

const uploadHistory = ref([])

const handleUpload = async (options) => {
  const { file } = options
  const formData = new FormData()
  formData.append('file', file)

  try {
    const res = await uploadFile(formData)
    uploadHistory.value.unshift({
      fileName: res.file_name,
      chunks: res.chunks_added,
      status: res.status,
      message: res.message,
      time: new Date().toLocaleString()
    })
    ElMessage.success(`File ${file.name} uploaded successfully`)
  } catch (error) {
    uploadHistory.value.unshift({
      fileName: file.name,
      chunks: 0,
      status: 'error',
      message: error.message || 'Upload failed',
      time: new Date().toLocaleString()
    })
    ElMessage.error(`Upload failed for ${file.name}`)
  }
}

const tableRowClassName = ({ rowIndex }) => {
  if (rowIndex === 0) {
    return 'success-row'
  }
  return ''
}
</script>

<style lang="scss" scoped>
.knowledge-container {
  max-width: 1000px;
  margin: 0 auto;
}

.page-header {
  margin-bottom: 30px;
  h2 {
    color: #1e293b;
    margin-bottom: 10px;
    font-weight: 600;
  }
  .subtitle {
    color: #64748b;
    font-size: 14px;
  }
}

.upload-card {
  background: linear-gradient(135deg, rgba(255, 255, 255, 0.9) 0%, rgba(248, 250, 252, 0.9) 100%);
  backdrop-filter: blur(10px);
  border: none;
  color: #2d3748;
  margin-bottom: 30px;
  box-shadow: 0 4px 20px rgba(0,0,0,0.1);
  border-radius: 16px;

  :deep(.el-card__header) {
    border-bottom: 1px solid #cbd5e0;
  }
}

.upload-area {
  padding: 20px;
  
  :deep(.el-upload-dragger) {
    background: linear-gradient(135deg, #f8fafc 0%, #edf2f7 100%);
    border-color: #cbd5e0;
    border-radius: 12px;
    
    &:hover {
      border-color: #667eea;
      background: linear-gradient(135deg, #ffffff 0%, #f8fafc 100%);
      box-shadow: 0 4px 12px rgba(102, 126, 234, 0.15);
    }
    
    .el-icon--upload {
      color: #667eea;
    }
    
    .el-upload__text {
      color: #4a5568;
      em {
        color: #667eea;
      }
    }
  }
}

.history-section {
  h3 {
    color: #1e293b;
    margin-bottom: 20px;
    font-weight: 600;
  }
  
  :deep(.el-table) {
    background: linear-gradient(135deg, rgba(255, 255, 255, 0.9) 0%, rgba(248, 250, 252, 0.9) 100%);
    backdrop-filter: blur(10px);
    color: #2d3748;
    --el-table-border-color: #cbd5e0;
    --el-table-header-bg-color: linear-gradient(135deg, #f8fafc 0%, #edf2f7 100%);
    --el-table-row-hover-bg-color: rgba(102, 126, 234, 0.05);
    border-radius: 12px;
    overflow: hidden;
    box-shadow: 0 4px 20px rgba(0,0,0,0.1);
    
    th, tr {
      background-color: transparent;
    }
    
    .success-row {
      background: linear-gradient(135deg, #f0fdf4 0%, #dcfce7 100%);
    }
  }
}
</style>
