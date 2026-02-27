<template>
  <view class="home-page">
    <!-- 顶部搜索栏 -->
    <view class="search-bar">
      <view class="location" @tap="chooseLocation">
        <text class="location-icon">📍</text>
        <text class="location-text">{{ cityName }}</text>
        <text class="arrow">▼</text>
      </view>
      <view class="search-input" @tap="goSearch">
        <text class="search-icon">🔍</text>
        <text class="search-placeholder">搜索农产品...</text>
      </view>
    </view>

    <!-- 分类导航 -->
    <view class="category-nav">
      <view class="category-item" v-for="cat in categories" :key="cat.id" @tap="goCategory(cat.id)">
        <view class="category-icon">{{ cat.icon }}</view>
        <text class="category-name">{{ cat.name }}</text>
      </view>
    </view>

    <!-- 附近农户 -->
    <view class="section">
      <view class="section-header">
        <text class="section-title">🍎 附近农户</text>
        <text class="section-more" @tap="goMore">更多 ></text>
      </view>
      <scroll-view scroll-x class="product-scroll">
        <view class="product-card" v-for="product in nearbyProducts" :key="product.id" @tap="goDetail(product.id)">
          <image class="product-image" :src="product.image" mode="aspectFill" />
          <view class="product-info">
            <text class="product-name">{{ product.title }}</text>
            <view class="product-meta">
              <text class="product-seller">👤 {{ product.seller }}</text>
              <text class="product-distance">{{ product.distance }}km</text>
            </view>
            <view class="product-price-row">
              <text class="product-price">¥{{ product.price }}</text>
              <text class="product-unit">/斤</text>
            </view>
          </view>
        </view>
      </scroll-view>
    </view>

    <!-- 新鲜推荐 -->
    <view class="section">
      <view class="section-header">
        <text class="section-title">🌟 新鲜推荐</text>
      </view>
      <view class="product-list">
        <view class="product-item" v-for="product in recommendProducts" :key="product.id" @tap="goDetail(product.id)">
          <image class="item-image" :src="product.image" mode="aspectFill" />
          <view class="item-info">
            <text class="item-name">{{ product.title }}</text>
            <text class="item-desc">{{ product.description }}</text>
            <view class="item-bottom">
              <view class="item-left">
                <text class="item-price">¥{{ product.price }}</text>
                <text class="item-seller">👤 {{ product.seller }}</text>
              </view>
              <view class="item-right">
                <text class="item-sold">已售{{ product.sold }}</text>
              </view>
            </view>
          </view>
        </view>
      </view>
    </view>
  </view>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'

// 城市名称
const cityName = ref('北京')

// 分类
const categories = ref([
  { id: 1, name: '水果', icon: '🍎' },
  { id: 2, name: '蔬菜', icon: '🥬' },
  { id: 3, name: '禽蛋', icon: '🥚' },
  { id: 4, name: '水产', icon: '🐟' },
  { id: 5, name: '杂粮', icon: '🌾' },
  { id: 6, name: '干货', icon: '🍄' }
])

// 附近商品
const nearbyProducts = ref([
  { id: 1, title: '烟台红富士苹果', seller: '果农老王', price: '29.9', distance: '50', image: '/static/images/apple.jpg', sold: 328 },
  { id: 2, title: '散养土鸡蛋', seller: '张阿姨', price: '35', distance: '80', image: '/static/images/egg.jpg', sold: 156 },
  { id: 3, title: '新鲜橙子', seller: '李大叔', price: '25', distance: '120', image: '/static/images/orange.jpg', sold: 89 }
])

// 推荐商品
const recommendProducts = ref([
  {
    id: 4,
    title: '山东烟台红富士苹果',
    description: '自家果园种植，不打农药，现摘现卖',
    seller: '果农老王',
    price: '29.9',
    sold: 328,
    image: '/static/images/apple.jpg'
  },
  {
    id: 5,
    title: '散养土鸡',
    description: '吃虫子长大，不喂饲料',
    seller: '张阿姨',
    price: '35',
    sold: 156,
    image: '/static/images/chicken.jpg'
  }
])

onMounted(() => {
  loadProducts()
  getLocation()
})

// 加载商品
function loadProducts() {
  // TODO: 调用API
}

// 获取位置
function getLocation() {
  uni.getLocation({
    type: 'wgs84',
    success: (res) => {
      console.log('位置:', res.latitude, res.longitude)
    }
  })
}

// 选择位置
function chooseLocation() {
  uni.chooseLocation({
    success: (res) => {
      cityName.value = res.name || '当前位置'
    }
  })
}

// 搜索
function goSearch() {
  uni.navigateTo({ url: '/src/pages/search/index' })
}

// 分类
function goCategory(id: number) {
  uni.navigateTo({ url: `/src/pages/category/index?id=${id}` })
}

// 更多
function goMore() {
  uni.navigateTo({ url: '/src/pages/list/index' })
}

// 详情
function goDetail(id: number) {
  uni.navigateTo({ url: `/src/pages/product/detail?id=${id}` })
}
</script>

<style lang="scss" scoped>
.home-page {
  min-height: 100vh;
  background-color: #F5F5F5;
}

.search-bar {
  display: flex;
  align-items: center;
  padding: 16px;
  background-color: #52C41A;
}

.location {
  display: flex;
  align-items: center;
  margin-right: 12px;
  color: #FFFFFF;
  font-size: 18px;
}

.location-icon {
  margin-right: 4px;
}

.location-text {
  max-width: 80px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.arrow {
  margin-left: 4px;
  font-size: 14px;
}

.search-input {
  flex: 1;
  display: flex;
  align-items: center;
  height: 40px;
  padding: 0 16px;
  background-color: #FFFFFF;
  border-radius: 20px;
}

.search-icon {
  margin-right: 8px;
  font-size: 18px;
}

.search-placeholder {
  color: #BFBFBF;
  font-size: 16px;
}

.category-nav {
  display: flex;
  justify-content: space-around;
  padding: 20px 0;
  background-color: #FFFFFF;
}

.category-item {
  display: flex;
  flex-direction: column;
  align-items: center;
}

.category-icon {
  font-size: 32px;
  margin-bottom: 8px;
}

.category-name {
  font-size: 16px;
  color: #595959;
}

.section {
  margin-top: 12px;
  padding: 16px;
  background-color: #FFFFFF;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.section-title {
  font-size: 22px;
  font-weight: 600;
  color: #262626;
}

.section-more {
  font-size: 16px;
  color: #52C41A;
}

.product-scroll {
  white-space: nowrap;
}

.product-card {
  display: inline-block;
  width: 160px;
  margin-right: 12px;
  background-color: #F5F5F5;
  border-radius: 12px;
  overflow: hidden;
}

.product-image {
  width: 160px;
  height: 120px;
}

.product-info {
  padding: 12px;
}

.product-name {
  display: block;
  font-size: 18px;
  font-weight: 500;
  color: #262626;
  margin-bottom: 8px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.product-meta {
  display: flex;
  justify-content: space-between;
  margin-bottom: 8px;
}

.product-seller {
  font-size: 14px;
  color: #8C8C8C;
}

.product-distance {
  font-size: 14px;
  color: #52C41A;
}

.product-price-row {
  display: flex;
  align-items: baseline;
}

.product-price {
  font-size: 22px;
  font-weight: 600;
  color: #F5222D;
}

.product-unit {
  font-size: 14px;
  color: #8C8C8C;
  margin-left: 4px;
}

.product-list {
  display: flex;
  flex-direction: column;
}

.product-item {
  display: flex;
  padding: 12px;
  margin-bottom: 12px;
  background-color: #F5F5F5;
  border-radius: 12px;
}

.item-image {
  width: 120px;
  height: 120px;
  border-radius: 8px;
  margin-right: 12px;
}

.item-info {
  flex: 1;
  display: flex;
  flex-direction: column;
}

.item-name {
  font-size: 20px;
  font-weight: 500;
  color: #262626;
  margin-bottom: 8px;
}

.item-desc {
  font-size: 16px;
  color: #8C8C8C;
  margin-bottom: 12px;
  overflow: hidden;
  text-overflow: ellipsis;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
}

.item-bottom {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
}

.item-left {
  display: flex;
  flex-direction: column;
}

.item-price {
  font-size: 24px;
  font-weight: 600;
  color: #F5222D;
}

.item-seller {
  font-size: 14px;
  color: #8C8C8C;
  margin-top: 4px;
}

.item-sold {
  font-size: 14px;
  color: #8C8C8C;
}
</style>
