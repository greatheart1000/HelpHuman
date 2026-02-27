<template>
  <view class="profile-page">
    <!-- 用户信息头部 -->
    <view class="user-header">
      <image class="user-avatar" :src="userInfo.avatar || '/static/images/default-avatar.png'" />
      <view class="user-info">
        <text class="user-name">{{ userInfo.nickname || '游客' }}</text>
        <view class="user-verified" v-if="userInfo.isVerified">
          <text class="verified-icon">✓</text>
          <text class="verified-text">已实名</text>
        </view>
      </view>
    </view>

    <!-- 数据统计 -->
    <view class="stats-card">
      <view class="stat-item" @tap="goMyProducts">
        <text class="stat-value">{{ stats.products }}</text>
        <text class="stat-label">我的商品</text>
      </view>
      <view class="stat-divider"></view>
      <view class="stat-item" @tap="goMyOrders">
        <text class="stat-value">{{ stats.orders }}</text>
        <text class="stat-label">我的订单</text>
      </view>
      <view class="stat-divider"></view>
      <view class="stat-item" @tap="goMyBalance">
        <text class="stat-value">¥{{ stats.balance }}</text>
        <text class="stat-label">余额</text>
      </view>
    </view>

    <!-- 功能菜单 -->
    <view class="menu-section">
      <view class="menu-item" @tap="goMyProducts">
        <view class="menu-left">
          <text class="menu-icon">🍎</text>
          <text class="menu-title">我的商品</text>
        </view>
        <text class="menu-arrow">></text>
      </view>
      <view class="menu-item" @tap="goMyOrders">
        <view class="menu-left">
          <text class="menu-icon">📦</text>
          <text class="menu-title">我的订单</text>
        </view>
        <text class="menu-arrow">></text>
      </view>
      <view class="menu-item" @tap="goMyBalance">
        <view class="menu-left">
          <text class="menu-icon">💰</text>
          <text class="menu-title">我的余额</text>
        </view>
        <view class="menu-right">
          <text class="menu-value">¥{{ stats.balance }}</text>
          <text class="menu-arrow">></text>
        </view>
      </view>
      <view class="menu-item" @tap="goWithdraw">
        <view class="menu-left">
          <text class="menu-icon">💳</text>
          <text class="menu-title">提现</text>
        </view>
        <text class="menu-arrow">></text>
      </view>
    </view>

    <view class="menu-section">
      <view class="menu-item" @tap="goVerify" v-if="!userInfo.isVerified">
        <view class="menu-left">
          <text class="menu-icon">✓</text>
          <text class="menu-title">实名认证</text>
          <text class="menu-tag">未认证</text>
        </view>
        <text class="menu-arrow">></text>
      </view>
      <view class="menu-item" @tap="goAddress">
        <view class="menu-left">
          <text class="menu-icon">📍</text>
          <text class="menu-title">收货地址</text>
        </view>
        <text class="menu-arrow">></text>
      </view>
      <view class="menu-item" @tap="goSettings">
        <view class="menu-left">
          <text class="menu-icon">⚙️</text>
          <text class="menu-title">设置</text>
        </view>
        <text class="menu-arrow">></text>
      </view>
    </view>

    <view class="menu-section">
      <view class="menu-item" @tap="goHelp">
        <view class="menu-left">
          <text class="menu-icon">❓</text>
          <text class="menu-title">帮助中心</text>
        </view>
        <text class="menu-arrow">></text>
      </view>
      <view class="menu-item" @tap="goAbout">
        <view class="menu-left">
          <text class="menu-icon">ℹ️</text>
          <text class="menu-title">关于我们</text>
        </view>
        <text class="menu-arrow">></text>
      </view>
    </view>

    <!-- 退出按钮 -->
    <view class="logout-section" v-if="isLoggedIn">
      <button class="logout-btn" @tap="logout">退出登录</button>
    </view>
  </view>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'

const userInfo = ref({
  nickname: '',
  avatar: '',
  isVerified: false
})

const stats = ref({
  products: 0,
  orders: 0,
  balance: '0.00'
})

const isLoggedIn = ref(false)

onMounted(() => {
  loadUserInfo()
})

function loadUserInfo() {
  const token = uni.getStorageSync('token')
  isLoggedIn.value = !!token

  if (token) {
    // TODO: 调用API获取用户信息
    userInfo.value = {
      nickname: '果农老王',
      avatar: '/static/images/avatar.jpg',
      isVerified: true
    }
    stats.value = {
      products: 5,
      orders: 12,
      balance: '1580.00'
    }
  }
}

function goMyProducts() {
  uni.navigateTo({ url: '/src/pages/my-products/index' })
}

function goMyOrders() {
  uni.switchTab({ url: '/src/pages/orders/index' })
}

function goMyBalance() {
  uni.navigateTo({ url: '/src/pages/balance/index' })
}

function goWithdraw() {
  uni.navigateTo({ url: '/src/pages/withdraw/index' })
}

function goVerify() {
  uni.navigateTo({ url: '/src/pages/verify/index' })
}

function goAddress() {
  uni.navigateTo({ url: '/src/pages/address/list' })
}

function goSettings() {
  uni.navigateTo({ url: '/src/pages/settings/index' })
}

function goHelp() {
  uni.navigateTo({ url: '/src/pages/help/index' })
}

function goAbout() {
  uni.navigateTo({ url: '/src/pages/about/index' })
}

function logout() {
  uni.showModal({
    title: '退出登录',
    content: '确定要退出吗？',
    success: (res) => {
      if (res.confirm) {
        uni.removeStorageSync('token')
        uni.removeStorageSync('userInfo')
        isLoggedIn.value = false
        userInfo.value = {
          nickname: '',
          avatar: '',
          isVerified: false
        }
        uni.showToast({ title: '已退出', icon: 'success' })
      }
    }
  })
}
</script>

<style lang="scss" scoped>
.profile-page {
  min-height: 100vh;
  background-color: #F5F5F5;
}

.user-header {
  display: flex;
  align-items: center;
  padding: 24px 16px;
  background-color: #52C41A;
}

.user-avatar {
  width: 72px;
  height: 72px;
  border-radius: 36px;
  border: 3px solid #FFFFFF;
  margin-right: 16px;
}

.user-info {
  flex: 1;
}

.user-name {
  display: block;
  font-size: 24px;
  font-weight: 600;
  color: #FFFFFF;
  margin-bottom: 8px;
}

.user-verified {
  display: inline-flex;
  align-items: center;
  padding: 4px 12px;
  background-color: rgba(255, 255, 255, 0.2);
  border-radius: 12px;
}

.verified-icon {
  font-size: 14px;
  color: #FFFFFF;
  margin-right: 4px;
}

.verified-text {
  font-size: 14px;
  color: #FFFFFF;
}

.stats-card {
  display: flex;
  margin: -32px 16px 16px;
  background-color: #FFFFFF;
  border-radius: 12px;
  padding: 20px 0;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
}

.stat-item {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
}

.stat-value {
  font-size: 24px;
  font-weight: 600;
  color: #262626;
  margin-bottom: 8px;
}

.stat-label {
  font-size: 16px;
  color: #8C8C8C;
}

.stat-divider {
  width: 1px;
  background-color: #F0F0F0;
}

.menu-section {
  background-color: #FFFFFF;
  margin-bottom: 12px;
}

.menu-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px;
  border-bottom: 1px solid #F5F5F5;
}

.menu-item:last-child {
  border-bottom: none;
}

.menu-left {
  display: flex;
  align-items: center;
  flex: 1;
}

.menu-icon {
  font-size: 24px;
  margin-right: 12px;
}

.menu-title {
  font-size: 18px;
  color: #262626;
}

.menu-tag {
  margin-left: 8px;
  padding: 2px 8px;
  font-size: 12px;
  color: #FFFFFF;
  background-color: #FA8C16;
  border-radius: 4px;
}

.menu-right {
  display: flex;
  align-items: center;
}

.menu-value {
  font-size: 18px;
  font-weight: 500;
  color: #F5222D;
  margin-right: 8px;
}

.menu-arrow {
  font-size: 16px;
  color: #BFBFBF;
}

.logout-section {
  padding: 24px 16px;
}

.logout-btn {
  width: 100%;
  height: 48px;
  font-size: 18px;
  color: #F5222D;
  background-color: #FFFFFF;
  border: 1px solid #F5222D;
  border-radius: 8px;
}
</style>
