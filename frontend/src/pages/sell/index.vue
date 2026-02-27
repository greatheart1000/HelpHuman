<template>
  <view class="sell-page">
    <view class="sell-header">
      <text class="header-title">🎤 我要卖货</text>
      <text class="header-subtitle">拍照说话，AI帮你轻松卖货</text>
    </view>

    <!-- 步骤1: 拍照片 -->
    <view class="step-section" v-if="step === 1">
      <view class="step-title">第1步: 给农产品拍张照片</view>
      <view class="step-content">
        <view class="camera-area" @tap="takePhoto">
          <image v-if="photos.length > 0" :src="photos[0]" class="preview-image" mode="aspectFill" />
          <view v-else class="camera-placeholder">
            <text class="camera-icon">📷</text>
            <text class="camera-text">点击拍照</text>
          </view>
        </view>
        <view class="photo-tips">
          <text class="tips-title">💡 小贴士:</text>
          <text class="tips-text">• 光线要好，白天拍最好</text>
          <text class="tips-text">• 拍清楚一点，让买家看到</text>
          <text class="tips-text">• 可以多拍几张</text>
        </view>
      </view>
      <view class="step-actions">
        <button class="btn btn-primary" @tap="nextStep" :disabled="photos.length === 0">
          下一步
        </button>
      </view>
    </view>

    <!-- 步骤2: 说话介绍 -->
    <view class="step-section" v-if="step === 2">
      <view class="step-title">第2步: 介绍一下你的产品</view>
      <view class="step-content">
        <view class="ai-recognized" v-if="aiResult.type">
          <text class="recognized-label">AI识别:</text>
          <text class="recognized-text">{{ aiResult.type }}</text>
        </view>
        <view class="voice-input-area">
          <view class="voice-btn-large" :class="{ recording: isRecording }" @tap="toggleRecord">
            <text class="voice-icon">{{ isRecording ? '⏹️' : '🎤' }}</text>
            <text class="voice-text">{{ isRecording ? '松开结束' : '按住说话' }}</text>
          </view>
          <view class="voice-result" v-if="voiceText">
            <text class="result-label">识别内容:</text>
            <text class="result-text">{{ voiceText }}</text>
          </view>
        </view>
        <view class="text-input-area">
          <textarea
            v-model="userInput"
            class="text-input"
            placeholder="或者打字输入..."
            :maxlength="200"
          />
        </view>
      </view>
      <view class="step-actions">
        <button class="btn btn-secondary" @tap="prevStep">上一步</button>
        <button class="btn btn-primary" @tap="nextStep" :disabled="!userInput">
          下一步
        </button>
      </view>
    </view>

    <!-- 步骤3: 设置价格 -->
    <view class="step-section" v-if="step === 3">
      <view class="step-title">第3步: 设置价格和库存</view>
      <view class="step-content">
        <view class="form-group">
          <text class="form-label">产品名称</text>
          <input v-model="productInfo.name" class="form-input" placeholder="如: 烟台红富士苹果" />
        </view>
        <view class="form-group">
          <text class="form-label">价格 (元/斤)</text>
          <view class="price-input-row">
            <input v-model="productInfo.price" type="digit" class="form-input price-input" placeholder="输入价格" />
            <view class="price-suggestion" v-if="priceSuggestion">
              <text class="suggestion-label">💡 建议卖:</text>
              <text class="suggestion-value">{{ priceSuggestion }} 元/斤</text>
            </view>
          </view>
        </view>
        <view class="form-group">
          <text class="form-label">库存 (斤)</text>
          <input v-model="productInfo.stock" type="number" class="form-input" placeholder="有多少斤可以卖" />
        </view>
        <view class="preview-card">
          <text class="preview-title">预览:</text>
          <text class="preview-name">{{ productInfo.name || '产品名称' }}</text>
          <text class="preview-desc">{{ userInput || '产品介绍...' }}</text>
          <view class="preview-price-row">
            <text class="preview-price">¥{{ productInfo.price || '0' }}</text>
            <text class="preview-stock">库存: {{ productInfo.stock || '0' }}斤</text>
          </view>
        </view>
      </view>
      <view class="step-actions">
        <button class="btn btn-secondary" @tap="prevStep">上一步</button>
        <button class="btn btn-primary" @tap="submitProduct" :disabled="!canSubmit">
          确认发布
        </button>
      </view>
    </view>
  </view>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'

const step = ref(1)
const photos = ref<string[]>([])
const isRecording = ref(false)
const voiceText = ref('')
const userInput = ref('')
const aiResult = ref({ type: '', quality: '' })
const productInfo = ref({
  name: '',
  price: '',
  stock: ''
})

const priceSuggestion = ref('')

const canSubmit = computed(() => {
  return productInfo.value.name && productInfo.value.price && productInfo.value.stock
})

// 拍照
function takePhoto() {
  uni.chooseImage({
    count: 9,
    sizeType: ['compressed'],
    sourceType: ['camera', 'album'],
    success: (res) => {
      photos.value = res.tempFilePaths
      // 模拟AI识别
      aiResult.value = { type: '橙子', quality: '优质' }
    }
  })
}

// 录音
function toggleRecord() {
  if (isRecording.value) {
    // 停止录音
    uni.stopRecord()
    isRecording.value = false
    // 模拟语音转文字
    voiceText.value = '我家橙子熟了，很甜，5块钱一斤'
    userInput.value = voiceText.value
    // 获取价格建议
    priceSuggestion.value = '4-6'
  } else {
    // 开始录音
    uni.startRecord()
    isRecording.value = true
  }
}

// 下一步
function nextStep() {
  if (step.value < 3) {
    step.value++
  }
}

// 上一步
function prevStep() {
  if (step.value > 1) {
    step.value--
  }
}

// 提交
function submitProduct() {
  uni.showLoading({ title: '发布中...' })
  setTimeout(() => {
    uni.hideLoading()
    uni.showToast({ title: '发布成功!', icon: 'success' })
    setTimeout(() => {
      uni.navigateBack()
    }, 1500)
  }, 2000)
}
</script>

<style lang="scss" scoped>
.sell-page {
  min-height: 100vh;
  background-color: #F5F5F5;
  padding: 20px;
}

.sell-header {
  text-align: center;
  margin-bottom: 24px;
}

.header-title {
  display: block;
  font-size: 28px;
  font-weight: 600;
  color: #262626;
  margin-bottom: 8px;
}

.header-subtitle {
  font-size: 18px;
  color: #8C8C8C;
}

.step-section {
  background-color: #FFFFFF;
  border-radius: 16px;
  padding: 20px;
}

.step-title {
  font-size: 22px;
  font-weight: 600;
  color: #262626;
  margin-bottom: 20px;
  text-align: center;
}

.step-content {
  margin-bottom: 20px;
}

.camera-area {
  width: 100%;
  height: 240px;
  background-color: #F5F5F5;
  border-radius: 12px;
  overflow: hidden;
  margin-bottom: 16px;
}

.preview-image {
  width: 100%;
  height: 100%;
}

.camera-placeholder {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
}

.camera-icon {
  font-size: 48px;
  margin-bottom: 12px;
}

.camera-text {
  font-size: 18px;
  color: #8C8C8C;
}

.photo-tips {
  background-color: #F6FFED;
  border-radius: 8px;
  padding: 12px;
}

.tips-title {
  display: block;
  font-size: 16px;
  font-weight: 500;
  color: #52C41A;
  margin-bottom: 8px;
}

.tips-text {
  display: block;
  font-size: 16px;
  color: #595959;
  line-height: 1.6;
}

.ai-recognized {
  background-color: #E6F7FF;
  border-radius: 8px;
  padding: 12px;
  margin-bottom: 16px;
}

.recognized-label {
  font-size: 16px;
  color: #1890FF;
  margin-right: 8px;
}

.recognized-text {
  font-size: 18px;
  font-weight: 500;
  color: #262626;
}

.voice-input-area {
  text-align: center;
  margin-bottom: 20px;
}

.voice-btn-large {
  width: 120px;
  height: 120px;
  margin: 0 auto 16px;
  border-radius: 50%;
  background-color: #52C41A;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  transition: all 0.3s;
}

.voice-btn-large.recording {
  background-color: #F5222D;
  animation: pulse 1s infinite;
}

@keyframes pulse {
  0%, 100% { transform: scale(1); }
  50% { transform: scale(1.05); }
}

.voice-icon {
  font-size: 32px;
  margin-bottom: 8px;
}

.voice-text {
  font-size: 18px;
  color: #FFFFFF;
}

.voice-result {
  background-color: #F5F5F5;
  border-radius: 8px;
  padding: 12px;
  margin-top: 16px;
}

.result-label {
  display: block;
  font-size: 16px;
  color: #8C8C8C;
  margin-bottom: 8px;
}

.result-text {
  font-size: 18px;
  color: #262626;
}

.text-input-area {
  margin-top: 16px;
}

.text-input {
  width: 100%;
  min-height: 100px;
  padding: 12px;
  font-size: 18px;
  border: 2px solid #D9D9D9;
  border-radius: 8px;
}

.form-group {
  margin-bottom: 20px;
}

.form-label {
  display: block;
  font-size: 18px;
  font-weight: 500;
  color: #262626;
  margin-bottom: 12px;
}

.form-input {
  width: 100%;
  height: 48px;
  padding: 0 16px;
  font-size: 18px;
  border: 2px solid #D9D9D9;
  border-radius: 8px;
}

.price-input-row {
  position: relative;
}

.price-suggestion {
  margin-top: 8px;
  padding: 8px 12px;
  background-color: #FFF7E6;
  border-radius: 6px;
}

.suggestion-label {
  font-size: 16px;
  color: #FA8C16;
  margin-right: 8px;
}

.suggestion-value {
  font-size: 18px;
  font-weight: 500;
  color: #262626;
}

.preview-card {
  background-color: #F5F5F5;
  border-radius: 12px;
  padding: 16px;
  margin-top: 16px;
}

.preview-title {
  display: block;
  font-size: 16px;
  color: #8C8C8C;
  margin-bottom: 12px;
}

.preview-name {
  display: block;
  font-size: 20px;
  font-weight: 500;
  color: #262626;
  margin-bottom: 8px;
}

.preview-desc {
  display: block;
  font-size: 16px;
  color: #595959;
  margin-bottom: 12px;
}

.preview-price-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.preview-price {
  font-size: 28px;
  font-weight: 600;
  color: #F5222D;
}

.preview-stock {
  font-size: 16px;
  color: #8C8C8C;
}

.step-actions {
  display: flex;
  gap: 12px;
}

.btn {
  flex: 1;
  height: 48px;
  font-size: 20px;
  border-radius: 8px;
  border: none;
}

.btn-primary {
  background-color: #52C41A;
  color: #FFFFFF;
}

.btn-primary:disabled {
  background-color: #D9D9D9;
}

.btn-secondary {
  background-color: #FFFFFF;
  color: #52C41A;
  border: 2px solid #52C41A;
}
</style>
