<template>
  <view class="detail-page">
    <!-- 商品图片轮播 -->
    <view class="image-section">
      <swiper
        class="image-swiper"
        :indicator-dots="product.images.length > 1"
        indicator-color="rgba(255, 255, 255, 0.5)"
        indicator-active-color="#FFFFFF"
        :autoplay="false"
        :circular="true"
      >
        <swiper-item v-for="(image, index) in product.images" :key="index">
          <image class="product-image" :src="image" mode="aspectFill" @tap="previewImage(index)" />
        </swiper-item>
      </swiper>
      <view class="image-count" v-if="product.images.length > 1">
        {{ currentImageIndex + 1 }}/{{ product.images.length }}
      </view>
    </view>

    <!-- 商品基本信息 -->
    <view class="product-info-section">
      <view class="price-row">
        <view class="price-main">
          <text class="price-symbol">¥</text>
          <text class="price-value">{{ product.price }}</text>
          <text class="price-unit">/{{ product.unit }}</text>
        </view>
        <view class="price-original" v-if="product.original_price">
          <text class="original-text">原价 ¥{{ product.original_price }}</text>
        </view>
      </view>

      <view class="title-row">
        <text class="product-title">{{ product.title }}</text>
        <view class="rating-badge">
          <text class="rating-icon">⭐</text>
          <text class="rating-value">{{ product.rating || '4.9' }}</text>
        </view>
      </view>

      <view class="meta-row">
        <view class="meta-item">
          <text class="meta-icon">📦</text>
          <text class="meta-text">库存 {{ product.stock }}{{ product.unit }}</text>
        </view>
        <view class="meta-item">
          <text class="meta-icon">📍</text>
          <text class="meta-text">距离您 {{ product.distance || '50' }}km</text>
        </view>
        <view class="meta-item">
          <text class="meta-icon">🔥</text>
          <text class="meta-text">已售 {{ product.sold_count }}{{ product.unit }}</text>
        </view>
      </view>

      <!-- 规格选择 -->
      <view class="spec-section" v-if="specs.length > 0">
        <view class="spec-header">
          <text class="spec-title">选择规格</text>
        </view>
        <view class="spec-list">
          <view
            v-for="spec in specs"
            :key="spec.id"
            class="spec-item"
            :class="{ active: selectedSpec?.id === spec.id }"
            @tap="selectSpec(spec)"
          >
            <text class="spec-name">{{ spec.name }}</text>
            <text class="spec-price">¥{{ spec.price }}/{{ product.unit }}</text>
          </view>
        </view>
      </view>
    </view>

    <!-- 分割线 -->
    <view class="divider"></view>

    <!-- 卖家信息 -->
    <view class="seller-section">
      <view class="section-header">
        <text class="section-title">👤 农户信息</text>
      </view>
      <view class="seller-card" @tap="goSellerProfile">
        <image class="seller-avatar" :src="product.seller?.avatar || '/static/images/default-avatar.png'" mode="aspectFill" />
        <view class="seller-info">
          <view class="seller-name-row">
            <text class="seller-name">{{ product.seller?.nickname || '农户' }}</text>
            <view class="verified-badge" v-if="product.seller?.is_verified">
              <text class="verified-icon">✅</text>
              <text class="verified-text">实名认证</text>
            </view>
          </view>
          <view class="seller-stats">
            <view class="stat-item">
              <text class="stat-icon">⭐</text>
              <text class="stat-value">{{ product.seller?.credit_score || 98 }}分</text>
            </view>
            <view class="stat-item">
              <text class="stat-icon">📦</text>
              <text class="stat-value">已售{{ product.seller?.sold_count || 100 }}+单</text>
            </view>
          </view>
          <view class="seller-location">
            <text class="location-icon">📍</text>
            <text class="location-text">{{ product.seller?.location || product.location }}</text>
          </view>
        </view>
        <view class="seller-arrow">
          <text class="arrow-icon">›</text>
        </view>
      </view>
    </view>

    <!-- 分割线 -->
    <view class="divider"></view>

    <!-- 农户故事/商品介绍 -->
    <view class="story-section">
      <view class="section-header">
        <text class="section-title">📖 农户故事</text>
      </view>
      <view class="story-content">
        <text class="story-text" :class="{ expanded: isStoryExpanded }">
          {{ product.story || product.description }}
        </text>
        <view class="expand-btn" v-if="hasLongStory" @tap="toggleStory">
          <text class="expand-text">{{ isStoryExpanded ? '收起 ▲' : '展开全文 ▼' }}</text>
        </view>
      </view>
    </view>

    <!-- 分割线 -->
    <view class="divider"></view>

    <!-- AI营销文案 -->
    <view class="ai-section" v-if="product.ai_generated_copy">
      <view class="section-header">
        <text class="section-title">🤖 AI推荐文案</text>
        <text class="section-subtitle">点击复制分享</text>
      </view>
      <view class="ai-cards">
        <view class="ai-card" @tap="copyText(product.ai_generated_copy?.wechat || '')">
          <view class="ai-card-header">
            <text class="ai-card-icon">💬</text>
            <text class="ai-card-title">朋友圈文案</text>
          </view>
          <text class="ai-card-content">{{ product.ai_generated_copy?.wechat }}</text>
          <view class="ai-card-footer">
            <text class="copy-text">点击复制</text>
          </view>
        </view>
        <view class="ai-card" @tap="copyText(product.ai_generated_copy?.xiaohongshu || '')">
          <view class="ai-card-header">
            <text class="ai-card-icon">📕</text>
            <text class="ai-card-title">小红书文案</text>
          </view>
          <text class="ai-card-content">{{ product.ai_generated_copy?.xiaohongshu }}</text>
          <view class="ai-card-footer">
            <text class="copy-text">点击复制</text>
          </view>
        </view>
      </view>
    </view>

    <!-- 分割线 -->
    <view class="divider"></view>

    <!-- 买家评价 -->
    <view class="review-section">
      <view class="section-header">
        <text class="section-title">💬 买家评价</text>
        <text class="section-count">({{ reviews.length }})</text>
        <text class="section-more" @tap="goAllReviews" v-if="reviews.length > 2">查看全部 ›</text>
      </view>
      <view class="review-list" v-if="reviews.length > 0">
        <view class="review-item" v-for="review in reviews.slice(0, 2)" :key="review.id">
          <view class="review-header">
            <image class="reviewer-avatar" :src="review.avatar" mode="aspectFill" />
            <text class="reviewer-name">{{ review.nickname }}</text>
            <view class="review-rating">
              <text v-for="i in 5" :key="i" class="star-icon">{{ i <= review.rating ? '⭐' : '☆' }}</text>
            </view>
          </view>
          <text class="review-content">{{ review.content }}</text>
          <text class="review-time">{{ review.created_at }}</text>
        </view>
      </view>
      <view class="empty-reviews" v-else>
        <text class="empty-text">暂无评价</text>
      </view>
    </view>

    <!-- 底部占位 -->
    <view class="bottom-placeholder"></view>

    <!-- 底部操作栏 -->
    <view class="bottom-bar">
      <view class="action-icons">
        <view class="action-icon-item" @tap="contactSeller">
          <text class="action-icon">💬</text>
          <text class="action-text">联系卖家</text>
        </view>
        <view class="action-icon-item" @tap="addToCart">
          <text class="action-icon">🛒</text>
          <text class="action-text">加购物车</text>
        </view>
      </view>
      <view class="action-buttons">
        <button class="btn btn-cart" @tap="addToCart">
          <text class="btn-text">加入购物车</text>
        </button>
        <button class="btn btn-buy" @tap="buyNow">
          <text class="btn-text">立即购买</text>
        </button>
      </view>
    </view>

    <!-- 规格选择弹窗 -->
    <view class="spec-modal" v-if="showSpecModal" @tap="closeSpecModal">
      <view class="spec-modal-content" @tap.stop>
        <view class="modal-header">
          <text class="modal-title">选择规格</text>
          <text class="modal-close" @tap="closeSpecModal">✕</text>
        </view>
        <view class="modal-body">
          <view class="modal-product">
            <image class="modal-image" :src="product.images[0]" mode="aspectFill" />
            <view class="modal-product-info">
              <text class="modal-price">¥{{ selectedSpec?.price || product.price }}</text>
              <text class="modal-stock">库存: {{ selectedSpec?.stock || product.stock }}{{ product.unit }}</text>
            </view>
          </view>
          <view class="modal-specs">
            <view
              v-for="spec in specs"
              :key="spec.id"
              class="modal-spec-item"
              :class="{ active: selectedSpec?.id === spec.id }"
              @tap="selectSpec(spec)"
            >
              <text class="modal-spec-name">{{ spec.name }}</text>
            </view>
          </view>
          <view class="quantity-section">
            <text class="quantity-label">购买数量</text>
            <view class="quantity-control">
              <view class="quantity-btn" @tap="decreaseQuantity">-</view>
              <text class="quantity-value">{{ quantity }}</text>
              <view class="quantity-btn" @tap="increaseQuantity">+</view>
            </view>
          </view>
        </view>
        <view class="modal-footer">
          <button class="btn btn-buy-full" @tap="confirmBuy">
            <text class="btn-text">确定</text>
          </button>
        </view>
      </view>
    </view>
  </view>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { getProductDetail } from '@/api/product'
import type { Product } from '@/api/product'

// 获取页面参数
const props = defineProps<{
  id?: string
}>()

// 商品数据
const product = ref<Product>({
  id: 0,
  title: '',
  description: '',
  story: '',
  images: [],
  price: 0,
  stock: 0,
  unit: '斤',
  sold_count: 0,
  location: '',
  category_id: 0,
  seller: {
    id: 0,
    nickname: '',
    avatar: '',
    credit_score: 98,
    is_verified: true
  },
  created_at: ''
})

// 当前图片索引
const currentImageIndex = ref(0)

// 规格相关
const specs = ref<Array<{ id: number; name: string; price: number; stock: number }>>([])
const selectedSpec = ref<{ id: number; name: string; price: number; stock: number } | null>(null)

// 数量
const quantity = ref(1)

// 弹窗控制
const showSpecModal = ref(false)

// 故事展开
const isStoryExpanded = ref(false)

// 评价列表
const reviews = ref<Array<{
  id: number
  avatar: string
  nickname: string
  rating: number
  content: string
  created_at: string
}>>([])

// 是否有长故事
const hasLongStory = computed(() => {
  return (product.value.story || product.value.description || '').length > 80
})

// 加载商品详情
async function loadProductDetail() {
  const productId = props.id || '1'

  // 模拟数据 - 实际应调用API
  // const res = await getProductDetail(Number(productId))

  // 模拟数据
  product.value = {
    id: Number(productId),
    title: '现摘橙子 | 新鲜当季水果',
    description: '我种了30年橙子，今年丰收，特别甜。没打农药，吃得放心。',
    story: '我种了30年橙子，今年丰收，特别甜。没打农药，吃得放心。5块钱一斤，买得多可以优惠。自家果园，现摘现发，保证新鲜！每一颗橙子都是精心培育，皮薄肉厚，汁水充足，甜度刚刚好。欢迎新老顾客品尝！',
    images: [
      '/static/images/orange.jpg',
      '/static/images/orange2.jpg',
      '/static/images/orange3.jpg'
    ],
    price: 5,
    original_price: 8,
    stock: 100,
    unit: '斤',
    sold_count: 328,
    distance: 50,
    location: '四川省成都市郫都区',
    rating: 4.9,
    category_id: 1,
    seller: {
      id: 1,
      nickname: '王大叔',
      avatar: '/static/images/seller-avatar.jpg',
      credit_score: 98,
      is_verified: true,
      sold_count: 100,
      location: '四川省成都市郫都区xxx村'
    },
    ai_generated_copy: {
      wechat: '新鲜橙子上市啦！自家果园现摘现发，30年老树，甜度爆表！无农药，放心吃！5元/斤，买多优惠~',
      xiaohongshu: '分享一个超棒的橙子果园！🍊\n自家种的橙子终于熟了，30年老树结出的果实，真的超级甜！\n无农药、无添加，纯天然种植\n现摘现发，新鲜直达\n只要5元/斤，性价比超高！\n#助农 #新鲜水果 #橙子'
    },
    created_at: '2026-02-20'
  }

  // 模拟规格
  specs.value = [
    { id: 1, name: '中果 (3-4两)', price: 5, stock: 50 },
    { id: 2, name: '大果 (4-5两)', price: 6, stock: 30 },
    { id: 3, name: '特大果 (5两以上)', price: 8, stock: 20 }
  ]

  // 模拟评价
  reviews.value = [
    {
      id: 1,
      avatar: '/static/images/user1.jpg',
      nickname: '李四',
      rating: 5,
      content: '橙子很甜，下次还买！包装也很好，没有坏的。',
      created_at: '2026-02-25'
    },
    {
      id: 2,
      avatar: '/static/images/user2.jpg',
      nickname: '王五',
      rating: 5,
      content: '很新鲜，汁水很多，老人小孩都爱吃！',
      created_at: '2026-02-23'
    },
    {
      id: 3,
      avatar: '/static/images/user3.jpg',
      nickname: '赵六',
      rating: 4,
      content: '味道不错，就是物流慢了点。',
      created_at: '2026-02-20'
    }
  ]
}

// 预览图片
function previewImage(index: number) {
  currentImageIndex.value = index
  uni.previewImage({
    urls: product.value.images,
    current: index
  })
}

// 选择规格
function selectSpec(spec: { id: number; name: string; price: number; stock: number }) {
  selectedSpec.value = spec
}

// 展开/收起故事
function toggleStory() {
  isStoryExpanded.value = !isStoryExpanded.value
}

// 复制文本
function copyText(text: string) {
  uni.setClipboardData({
    data: text,
    success: () => {
      uni.showToast({
        title: '已复制到剪贴板',
        icon: 'success'
      })
    }
  })
}

// 联系卖家
function contactSeller() {
  uni.navigateTo({
    url: `/src/pages/chat/index?seller_id=${product.value.seller?.id}`
  })
}

// 加入购物车
function addToCart() {
  if (specs.value.length > 0 && !selectedSpec.value) {
    showSpecModal.value = true
    return
  }

  // TODO: 调用API加入购物车
  uni.showToast({
    title: '已加入购物车',
    icon: 'success'
  })
}

// 立即购买
function buyNow() {
  if (specs.value.length > 0 && !selectedSpec.value) {
    showSpecModal.value = true
    return
  }

  // 跳转到订单确认页
  uni.navigateTo({
    url: `/src/pages/order/confirm?product_id=${product.value.id}&quantity=${quantity.value}&spec_id=${selectedSpec.value?.id || ''}`
  })
}

// 关闭规格弹窗
function closeSpecModal() {
  showSpecModal.value = false
}

// 增加数量
function increaseQuantity() {
  const maxStock = selectedSpec.value?.stock || product.value.stock
  if (quantity.value < maxStock) {
    quantity.value++
  }
}

// 减少数量
function decreaseQuantity() {
  if (quantity.value > 1) {
    quantity.value--
  }
}

// 确认购买
function confirmBuy() {
  showSpecModal.value = false
  buyNow()
}

// 查看所有评价
function goAllReviews() {
  uni.navigateTo({
    url: `/src/pages/product/reviews?product_id=${product.value.id}`
  })
}

// 查看卖家主页
function goSellerProfile() {
  uni.navigateTo({
    url: `/src/pages/seller/index?id=${product.value.seller?.id}`
  })
}

onMounted(() => {
  loadProductDetail()
})
</script>

<style lang="scss" scoped>
.detail-page {
  min-height: 100vh;
  background-color: #F5F5F5;
  padding-bottom: 0;
}

/* 图片轮播区域 */
.image-section {
  position: relative;
  width: 100%;
  height: 375px;
  background-color: #FFFFFF;
}

.image-swiper {
  width: 100%;
  height: 100%;
}

.product-image {
  width: 100%;
  height: 100%;
}

.image-count {
  position: absolute;
  right: 16px;
  bottom: 16px;
  background-color: rgba(0, 0, 0, 0.5);
  color: #FFFFFF;
  padding: 4px 12px;
  border-radius: 12px;
  font-size: 14px;
}

/* 商品信息区域 */
.product-info-section {
  background-color: #FFFFFF;
  padding: 16px;
}

.price-row {
  display: flex;
  align-items: baseline;
  margin-bottom: 12px;
}

.price-main {
  display: flex;
  align-items: baseline;
}

.price-symbol {
  font-size: 18px;
  color: #F5222D;
  font-weight: 500;
}

.price-value {
  font-size: 32px;
  color: #F5222D;
  font-weight: 600;
}

.price-unit {
  font-size: 14px;
  color: #F5222D;
  margin-left: 4px;
}

.price-original {
  margin-left: 12px;
}

.original-text {
  font-size: 14px;
  color: #8C8C8C;
  text-decoration: line-through;
}

.title-row {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 12px;
}

.product-title {
  flex: 1;
  font-size: 22px;
  font-weight: 600;
  color: #262626;
  line-height: 1.4;
  margin-right: 12px;
}

.rating-badge {
  display: flex;
  align-items: center;
  background-color: #FFF7E6;
  padding: 4px 8px;
  border-radius: 4px;
}

.rating-icon {
  font-size: 14px;
  margin-right: 4px;
}

.rating-value {
  font-size: 14px;
  color: #FA8C16;
  font-weight: 500;
}

.meta-row {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
}

.meta-item {
  display: flex;
  align-items: center;
}

.meta-icon {
  font-size: 14px;
  margin-right: 4px;
}

.meta-text {
  font-size: 14px;
  color: #8C8C8C;
}

/* 规格选择 */
.spec-section {
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px solid #F0F0F0;
}

.spec-header {
  margin-bottom: 12px;
}

.spec-title {
  font-size: 16px;
  font-weight: 500;
  color: #262626;
}

.spec-list {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
}

.spec-item {
  padding: 8px 16px;
  border: 2px solid #D9D9D9;
  border-radius: 8px;
  display: flex;
  flex-direction: column;
  align-items: center;
}

.spec-item.active {
  border-color: #52C41A;
  background-color: #F6FFED;
}

.spec-name {
  font-size: 14px;
  color: #262626;
}

.spec-price {
  font-size: 12px;
  color: #8C8C8C;
  margin-top: 4px;
}

/* 分割线 */
.divider {
  height: 12px;
  background-color: #F5F5F5;
}

/* 通用区块头部 */
.section-header {
  display: flex;
  align-items: center;
  margin-bottom: 16px;
}

.section-title {
  font-size: 18px;
  font-weight: 600;
  color: #262626;
}

.section-subtitle {
  font-size: 12px;
  color: #8C8C8C;
  margin-left: 8px;
}

.section-count {
  font-size: 14px;
  color: #8C8C8C;
  margin-left: 4px;
}

.section-more {
  margin-left: auto;
  font-size: 14px;
  color: #52C41A;
}

/* 卖家信息 */
.seller-section {
  background-color: #FFFFFF;
  padding: 16px;
}

.seller-card {
  display: flex;
  align-items: center;
  padding: 16px;
  background-color: #F5F5F5;
  border-radius: 12px;
}

.seller-avatar {
  width: 64px;
  height: 64px;
  border-radius: 50%;
  margin-right: 12px;
}

.seller-info {
  flex: 1;
}

.seller-name-row {
  display: flex;
  align-items: center;
  margin-bottom: 8px;
}

.seller-name {
  font-size: 18px;
  font-weight: 600;
  color: #262626;
  margin-right: 8px;
}

.verified-badge {
  display: flex;
  align-items: center;
  background-color: #E6F7FF;
  padding: 2px 8px;
  border-radius: 4px;
}

.verified-icon {
  font-size: 12px;
  margin-right: 4px;
}

.verified-text {
  font-size: 12px;
  color: #1890FF;
}

.seller-stats {
  display: flex;
  gap: 16px;
  margin-bottom: 8px;
}

.stat-item {
  display: flex;
  align-items: center;
}

.stat-icon {
  font-size: 14px;
  margin-right: 4px;
}

.stat-value {
  font-size: 14px;
  color: #595959;
}

.seller-location {
  display: flex;
  align-items: center;
}

.location-icon {
  font-size: 14px;
  margin-right: 4px;
}

.location-text {
  font-size: 14px;
  color: #8C8C8C;
}

.seller-arrow {
  padding: 8px;
}

.arrow-icon {
  font-size: 24px;
  color: #BFBFBF;
}

/* 农户故事 */
.story-section {
  background-color: #FFFFFF;
  padding: 16px;
}

.story-content {
  background-color: #FAFAFA;
  border-radius: 8px;
  padding: 12px;
}

.story-text {
  font-size: 16px;
  color: #595959;
  line-height: 1.6;
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.story-text.expanded {
  -webkit-line-clamp: unset;
}

.expand-btn {
  text-align: center;
  padding-top: 8px;
}

.expand-text {
  font-size: 14px;
  color: #52C41A;
}

/* AI营销文案 */
.ai-section {
  background-color: #FFFFFF;
  padding: 16px;
}

.ai-cards {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.ai-card {
  background: linear-gradient(135deg, #F6FFED 0%, #E6F7FF 100%);
  border-radius: 12px;
  padding: 16px;
}

.ai-card-header {
  display: flex;
  align-items: center;
  margin-bottom: 8px;
}

.ai-card-icon {
  font-size: 18px;
  margin-right: 8px;
}

.ai-card-title {
  font-size: 16px;
  font-weight: 500;
  color: #262626;
}

.ai-card-content {
  font-size: 14px;
  color: #595959;
  line-height: 1.6;
  margin-bottom: 8px;
}

.ai-card-footer {
  text-align: right;
}

.copy-text {
  font-size: 12px;
  color: #52C41A;
}

/* 评价区域 */
.review-section {
  background-color: #FFFFFF;
  padding: 16px;
}

.review-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.review-item {
  padding-bottom: 16px;
  border-bottom: 1px solid #F0F0F0;
}

.review-item:last-child {
  padding-bottom: 0;
  border-bottom: none;
}

.review-header {
  display: flex;
  align-items: center;
  margin-bottom: 8px;
}

.reviewer-avatar {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  margin-right: 8px;
}

.reviewer-name {
  font-size: 14px;
  color: #262626;
  flex: 1;
}

.review-rating {
  display: flex;
}

.star-icon {
  font-size: 12px;
  margin-left: 2px;
}

.review-content {
  font-size: 15px;
  color: #595959;
  line-height: 1.5;
  margin-bottom: 8px;
}

.review-time {
  font-size: 12px;
  color: #BFBFBF;
}

.empty-reviews {
  text-align: center;
  padding: 24px;
}

.empty-text {
  font-size: 14px;
  color: #8C8C8C;
}

/* 底部占位 */
.bottom-placeholder {
  height: 80px;
}

/* 底部操作栏 */
.bottom-bar {
  position: fixed;
  bottom: 0;
  left: 0;
  right: 0;
  height: 72px;
  background-color: #FFFFFF;
  display: flex;
  align-items: center;
  padding: 0 16px;
  box-shadow: 0 -2px 8px rgba(0, 0, 0, 0.1);
  z-index: 100;
}

.action-icons {
  display: flex;
  gap: 24px;
  margin-right: 16px;
}

.action-icon-item {
  display: flex;
  flex-direction: column;
  align-items: center;
}

.action-icon {
  font-size: 24px;
}

.action-text {
  font-size: 12px;
  color: #595959;
  margin-top: 2px;
}

.action-buttons {
  flex: 1;
  display: flex;
  gap: 12px;
}

.btn {
  flex: 1;
  height: 48px;
  border-radius: 24px;
  display: flex;
  align-items: center;
  justify-content: center;
  border: none;
}

.btn-cart {
  background-color: #FFF7E6;
  border: 2px solid #FA8C16;
}

.btn-cart .btn-text {
  color: #FA8C16;
  font-size: 18px;
  font-weight: 500;
}

.btn-buy {
  background-color: #52C41A;
}

.btn-buy .btn-text {
  color: #FFFFFF;
  font-size: 18px;
  font-weight: 500;
}

/* 规格弹窗 */
.spec-modal {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background-color: rgba(0, 0, 0, 0.5);
  z-index: 200;
  display: flex;
  align-items: flex-end;
}

.spec-modal-content {
  width: 100%;
  background-color: #FFFFFF;
  border-radius: 16px 16px 0 0;
  max-height: 80vh;
  overflow: hidden;
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px;
  border-bottom: 1px solid #F0F0F0;
}

.modal-title {
  font-size: 18px;
  font-weight: 600;
  color: #262626;
}

.modal-close {
  font-size: 20px;
  color: #8C8C8C;
  padding: 4px 8px;
}

.modal-body {
  padding: 16px;
}

.modal-product {
  display: flex;
  align-items: center;
  margin-bottom: 16px;
}

.modal-image {
  width: 80px;
  height: 80px;
  border-radius: 8px;
  margin-right: 12px;
}

.modal-product-info {
  display: flex;
  flex-direction: column;
}

.modal-price {
  font-size: 24px;
  font-weight: 600;
  color: #F5222D;
}

.modal-stock {
  font-size: 14px;
  color: #8C8C8C;
  margin-top: 4px;
}

.modal-specs {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  margin-bottom: 16px;
}

.modal-spec-item {
  padding: 8px 20px;
  border: 2px solid #D9D9D9;
  border-radius: 8px;
}

.modal-spec-item.active {
  border-color: #52C41A;
  background-color: #F6FFED;
}

.modal-spec-name {
  font-size: 16px;
  color: #262626;
}

.quantity-section {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.quantity-label {
  font-size: 16px;
  color: #262626;
}

.quantity-control {
  display: flex;
  align-items: center;
}

.quantity-btn {
  width: 36px;
  height: 36px;
  background-color: #F5F5F5;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 20px;
  color: #262626;
}

.quantity-value {
  width: 60px;
  text-align: center;
  font-size: 18px;
  font-weight: 500;
  color: #262626;
}

.modal-footer {
  padding: 16px;
  border-top: 1px solid #F0F0F0;
}

.btn-buy-full {
  width: 100%;
  height: 48px;
  background-color: #52C41A;
  border-radius: 24px;
}

.btn-buy-full .btn-text {
  color: #FFFFFF;
  font-size: 18px;
  font-weight: 500;
}
</style>
