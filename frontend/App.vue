<script setup lang="ts">
import { onLaunch, onShow, onHide } from '@dcloudio/uni-app'

onLaunch(() => {
  console.log('App Launch - 帮助网助农直通车启动')
  // 初始化应用
  initApp()
})

onShow(() => {
  console.log('App Show')
})

onHide(() => {
  console.log('App Hide')
})

// 初始化应用
function initApp() {
  // 检查更新
  checkUpdate()

  // 获取用户位置
  getUserLocation()

  // 初始化用户信息
  const token = uni.getStorageSync('token')
  if (token) {
    // 验证token有效性
    verifyToken(token)
  }
}

// 检查更新
function checkUpdate() {
  if (uni.canIUse('getUpdateManager')) {
    const updateManager = uni.getUpdateManager()
    updateManager.onCheckForUpdate((res) => {
      console.log('是否有新版本:', res.hasUpdate)
    })
    updateManager.onUpdateReady(() => {
      uni.showModal({
        title: '更新提示',
        content: '新版本已经准备好，是否重启应用？',
        success: (res) => {
          if (res.confirm) {
            updateManager.applyUpdate()
          }
        }
      })
    })
  }
}

// 获取用户位置
function getUserLocation() {
  uni.getLocation({
    type: 'wgs84',
    success: (res) => {
      uni.setStorageSync('location', {
        latitude: res.latitude,
        longitude: res.longitude
      })
    },
    fail: () => {
      console.log('获取位置失败，使用默认位置')
    }
  })
}

// 验证token
async function verifyToken(token: string) {
  try {
    // TODO: 调用API验证token
    console.log('验证token:', token)
  } catch (error) {
    console.error('Token验证失败:', error)
    uni.removeStorageSync('token')
  }
}
</script>

<style lang="scss">
/* 全局样式 */
@import '@/styles/global.scss';

/* 隐藏滚动条但允许滚动 */
::-webkit-scrollbar {
  display: none;
  width: 0;
  height: 0;
  color: transparent;
}

/* 页面背景 */
page {
  background-color: #F5F5F5;
  font-size: 18px; /* 老年人友好 */
  color: #262626;
  line-height: 1.6;
}

/* 文本可选中样式 */
.selectable {
  user-select: text;
  -webkit-user-select: text;
}

/* 禁止文本选择 */
.no-select {
  user-select: none;
  -webkit-user-select: none;
}
</style>
