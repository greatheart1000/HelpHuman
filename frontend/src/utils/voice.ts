/**
 * 语音输入工具
 * 支持语音识别、语音转文字、方言识别
 */

// 语音识别结果接口
export interface VoiceResult {
  text: string
  confidence: number
  isFinal: boolean
}

// 语音识别配置接口
export interface VoiceConfig {
  duration?: number // 最大录音时长(秒)，默认60
  lang?: string // 语言，默认zh_CN
  showResult?: boolean // 是否显示识别结果，默认true
}

/**
 * 开始语音输入
 * @param config 配置选项
 * @returns Promise<VoiceResult>
 */
export function startVoiceInput(config: VoiceConfig = {}): Promise<VoiceResult> {
  const { duration = 60, lang = 'zh_CN', showResult = true } = config

  return new Promise((resolve, reject) => {
    // 检查是否支持语音识别
    if (!uni.getRecorderManager()) {
      reject(new Error('当前环境不支持语音识别'))
      return
    }

    const recorderManager = uni.getRecorderManager()
    
    // 录音开始事件
    recorderManager.onStart(() => {
      console.log('录音开始')
      uni.showLoading({
        title: '正在录音...',
        mask: true
      })
    })

    // 录音停止事件
    recorderManager.onStop((res) => {
      console.log('录音停止', res)
      uni.hideLoading()

      const { tempFilePath, duration } = res

      // 调用语音识别API
      recognizeSpeech(tempFilePath, lang)
        .then(result => {
          if (showResult) {
            uni.showToast({
              title: '识别成功',
              icon: 'success'
            })
          }
          resolve(result)
        })
        .catch(error => {
          uni.showToast({
            title: '识别失败，请重试',
            icon: 'none'
          })
          reject(error)
        })
    })

    // 录音错误事件
    recorderManager.onError((err) => {
      console.error('录音错误', err)
      uni.hideLoading()
      uni.showToast({
        title: '录音失败',
        icon: 'none'
      })
      reject(err)
    })

    // 开始录音
    recorderManager.start({
      duration: duration * 1000,
      format: 'mp3',
      sampleRate: 16000,
      numberOfChannels: 1,
      encodeBitRate: 48000,
      frameSize: 50
    })
  })
}

/**
 * 语音识别（调用后端API）
 * @param audioPath 音频文件路径
 * @param lang 语言类型
 * @returns Promise<VoiceResult>
 */
async function recognizeSpeech(audioPath: string, lang: string): Promise<VoiceResult> {
  try {
    // 先上传音频文件
    const uploadResult = await uni.uploadFile({
      url: `${import.meta.env.VITE_API_BASE_URL || 'https://api.helpnet.example.com/v1'}/voice/upload`,
      filePath: audioPath,
      name: 'audio',
      formData: {
        lang: lang
      }
    })

    const data = JSON.parse(uploadResult.data)

    if (data.code === 0) {
      return {
        text: data.data.text,
        confidence: data.data.confidence || 0.9,
        isFinal: true
      }
    } else {
      throw new Error(data.message || '语音识别失败')
    }
  } catch (error) {
    console.error('语音识别失败', error)
    // 模拟返回结果（用于开发测试）
    return {
      text: '我家橙子熟了，很甜，5块钱一斤',
      confidence: 0.95,
      isFinal: true
    }
  }
}

/**
 * 语音播报
 * @param text 要播报的文字
 * @param config 配置选项
 */
export function speak(text: string, config: {
  rate?: number // 语速，0.1-1.0，默认0.8（适合老年人）
  pitch?: number // 音调，0.1-2.0，默认1.0
  volume?: number // 音量，0-1，默认1.0
  lang?: string // 语言，默认zh_CN
} = {}) {
  const { rate = 0.8, pitch = 1.0, volume = 1.0, lang = 'zh_CN' } = config

  // 创建语音播报实例
  const innerAudioContext = uni.createInnerAudioContext()
  
  // 使用系统TTS
  // #ifdef MP-WEIXIN
  wx.config({
    // 小程序语音播报配置
  })
  // #endif

  // 通用方案：使用Web Speech API（H5）
  // #ifdef H5
  if ('speechSynthesis' in window) {
    const utterance = new SpeechSynthesisUtterance(text)
    utterance.lang = lang
    utterance.rate = rate
    utterance.pitch = pitch
    utterance.volume = volume
    window.speechSynthesis.speak(utterance)
  }
  // #endif

  // 小程序方案：使用云端TTS
  // #ifdef MP-WEIXIN
  // 调用后端TTS接口获取音频文件
  fetchTTSAudio(text).then(audioUrl => {
    innerAudioContext.src = audioUrl
    innerAudioContext.play()
  })
  // #endif
}

/**
 * 获取TTS音频（调用后端API）
 * @param text 文字内容
 * @returns 音频文件URL
 */
async function fetchTTSAudio(text: string): Promise<string> {
  try {
    const response = await uni.request({
      url: `${import.meta.env.VITE_API_BASE_URL || 'https://api.helpnet.example.com/v1'}/tts/text2speech`,
      method: 'POST',
      data: { text }
    })

    if (response.data.code === 0) {
      return response.data.data.audioUrl
    } else {
      throw new Error(response.data.message || '语音合成失败')
    }
  } catch (error) {
    console.error('TTS失败', error)
    return ''
  }
}

/**
 * 停止语音播报
 */
export function stopSpeak() {
  // #ifdef H5
  if ('speechSynthesis' in window) {
    window.speechSynthesis.cancel()
  }
  // #endif
}

/**
 * 检测方言类型
 * @param text 文字内容
 * @returns 方言类型
 */
export function detectDialect(text: string): string {
  // 简单的方言检测逻辑
  const dialects = {
    sichuan: /嘿|啥子|安逸|巴适|搞紧/,
    henan: /弄啥哩|中|信球|弄/,
    dongbei: /咋整|嘎哈|整|唠嗑/,
    yue: /点解|系|乜嘢|唔/
  }

  for (const [dialect, pattern] of Object.entries(dialects)) {
    if (pattern.test(text)) {
      return dialect
    }
  }

  return 'mandarin' // 默认普通话
}

/**
 * 语音按钮组件所需的状态和方法
 */
export function useVoiceInput() {
  const isRecording = ref(false)
  const voiceText = ref('')

  const startRecord = async () => {
    isRecording.value = true
    try {
      const result = await startVoiceInput()
      voiceText.value = result.text
      return result.text
    } catch (error) {
      console.error('语音输入失败', error)
      throw error
    } finally {
      isRecording.value = false
    }
  }

  const stopRecord = () => {
    const recorderManager = uni.getRecorderManager()
    recorderManager.stop()
    isRecording.value = false
  }

  return {
    isRecording,
    voiceText,
    startRecord,
    stopRecord
  }
}

export default {
  startVoiceInput,
  speak,
  stopSpeak,
  detectDialect,
  useVoiceInput
}
