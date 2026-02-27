<template>
  <view class="cart-page">
    <!-- 购物车列表 -->
    <scroll-view class="cart-list" scroll-y @scrolltolower="loadMore">
      <view v-if="loading && cartItems.length === 0" class="loading">
        <text>加载中...</text>
      </view>
      <view v-else-if="cartItems.length === 0" class="empty">
        <text class="empty-icon">🛒</text>
        <text class="empty-text">购物车空空如也</text>
        <button class="go-shop-btn" @tap="goToShop">去逛逛</button>
      </view>
      <view v-else>
        <view class="cart-card" v-for="item in cartItems" :key="item.id">
          <view class="cart-item">
            <!-- 选择框 -->
            <view class="checkbox" @tap="toggleSelect(item)">
              <view class="checkbox-inner" :class="{ checked: item.selected }">
                <text v-if="item.selected">✓</text>
              </view>
            </view>
            <!-- 商品图片 -->
            <image class="product-image" :src="item.product.cover_image" mode="aspectFill" @tap="goDetail(item.product.id)" />
            <!-- 商品信息 -->
            <view class="product-info">
              <text class="product-name" @tap="goDetail(item.product.id)">{{ item.product.title }}</text>
              <text class="product-seller">{{ item.product.seller.nickname }}</text>
              <view class="price-row">
                <text class="product-price">¥{{ item.product.price }}</text>
                <text class="product-unit">/{{ item.product.unit }}</text>
                <text v-if="item.product.original_price" class="original-price">¥{{ item.product.original_price }}</text>
              </view>
            </view>
          </view>
          <!-- 数量控制 -->
          <view class="quantity-control">
            <button class="qty-btn" :disabled="item.quantity <= 1" @tap="decreaseQuantity(item)">-</button>
            <input class="qty-input" type="number" :value="item.quantity" @blur="updateQuantity(item, $event)" />
            <button class="qty-btn" :disabled="item.quantity >= item.product.stock" @tap="increaseQuantity(item)">+</button>
          </view>
          <!-- 删除按钮 -->
          <view class="delete-btn" @tap="confirmDelete(item)">
            <text>删除</text>
          </view>
        </view>
      </view>
    </scroll-view>

    <!-- 底部结算栏 -->
    <view class="cart-footer" v-if="cartItems.length > 0">
      <view class="select-all" @tap="toggleSelectAll">
        <view class="checkbox-inner" :class="{ checked: isAllSelected }">
          <text v-if="isAllSelected">✓</text>
        </view>
        <text class="select-all-text">全选</text>
      </view>
      <view class="footer-right">
        <view class="total-info">
          <text class="total-label">合计:</text>
          <text class="total-price">¥{{ totalPrice }}</text>
        </view>
        <button class="checkout-btn" :disabled="selectedCount === 0" @tap="goCheckout">
          结算({{ selectedCount }})
        </button>
      </view>
    </view>
  </view>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import {
  getCartList,
  updateCartQuantity,
  removeFromCart,
  toggleCartItemSelect,
  toggleAllSelect
} from '@/api/cart'
import type { CartItem } from '@/api/cart'

const cartItems = ref<CartItem[]>([])
const loading = ref(false)

onMounted(() => {
  loadCartList()
})

// 是否全选
const isAllSelected = computed(() => {
  return cartItems.value.length > 0 && cartItems.value.every(item => item.selected)
})

// 选中数量
const selectedCount = computed(() => {
  return cartItems.value.filter(item => item.selected).reduce((sum, item) => sum + item.quantity, 0)
})

// 总价
const totalPrice = computed(() => {
  const total = cartItems.value
    .filter(item => item.selected)
    .reduce((sum, item) => sum + item.product.price * item.quantity, 0)
  return total.toFixed(2)
})

// 加载购物车列表
async function loadCartList() {
  loading.value = true
  try {
    // TODO: 调用真实API
    // const res = await getCartList()
    // cartItems.value = res.data

    // 模拟数据
    setTimeout(() => {
      cartItems.value = [
        {
          id: 1,
          product_id: 101,
          product: {
            id: 101,
            title: '烟台红富士苹果 新鲜当季水果',
            cover_image: '/static/images/apple.jpg',
            price: 29.9,
            original_price: 39.9,
            stock: 100,
            unit: '斤',
            seller: { id: 1, nickname: '老王果园' }
          },
          quantity: 5,
          selected: true,
          created_at: '2026-02-27 10:00:00'
        },
        {
          id: 2,
          product_id: 102,
          product: {
            id: 102,
            title: '农家散养土鸡蛋 30枚装',
            cover_image: '/static/images/egg.jpg',
            price: 35,
            original_price: 45,
            stock: 50,
            unit: '盒',
            seller: { id: 2, nickname: '张大妈农场' }
          },
          quantity: 2,
          selected: false,
          created_at: '2026-02-26 15:30:00'
        },
        {
          id: 3,
          product_id: 103,
          product: {
            id: 103,
            title: '东北五常大米 新米现磨',
            cover_image: '/static/images/rice.jpg',
            price: 58,
            stock: 200,
            unit: '10斤',
            seller: { id: 3, nickname: '黑土地粮仓' }
          },
          quantity: 1,
          selected: true,
          created_at: '2026-02-25 09:00:00'
        }
      ]
      loading.value = false
    }, 500)
  } catch (error) {
    console.error('加载购物车失败', error)
    loading.value = false
  }
}

function loadMore() {
  // 购物车一般不分页
}

// 切换单个商品选中状态
async function toggleSelect(item: CartItem) {
  try {
    // TODO: 调用真实API
    // await toggleCartItemSelect(item.id, !item.selected)
    item.selected = !item.selected
  } catch (error) {
    console.error('切换选中状态失败', error)
  }
}

// 切换全选
async function toggleSelectAll() {
  try {
    const newSelected = !isAllSelected.value
    // TODO: 调用真实API
    // await toggleAllSelect(newSelected)
    cartItems.value.forEach(item => {
      item.selected = newSelected
    })
  } catch (error) {
    console.error('全选操作失败', error)
  }
}

// 减少数量
async function decreaseQuantity(item: CartItem) {
  if (item.quantity <= 1) return
  try {
    // TODO: 调用真实API
    // await updateCartQuantity(item.id, item.quantity - 1)
    item.quantity--
  } catch (error) {
    console.error('更新数量失败', error)
  }
}

// 增加数量
async function increaseQuantity(item: CartItem) {
  if (item.quantity >= item.product.stock) {
    uni.showToast({ title: '已达库存上限', icon: 'none' })
    return
  }
  try {
    // TODO: 调用真实API
    // await updateCartQuantity(item.id, item.quantity + 1)
    item.quantity++
  } catch (error) {
    console.error('更新数量失败', error)
  }
}

// 手动输入数量
async function updateQuantity(item: CartItem, event: any) {
  const value = parseInt(event.detail.value) || 1
  let newQuantity = Math.max(1, Math.min(value, item.product.stock))

  try {
    // TODO: 调用真实API
    // await updateCartQuantity(item.id, newQuantity)
    item.quantity = newQuantity
  } catch (error) {
    console.error('更新数量失败', error)
  }
}

// 确认删除
function confirmDelete(item: CartItem) {
  uni.showModal({
    title: '提示',
    content: '确定要删除该商品吗？',
    success: async (res) => {
      if (res.confirm) {
        await deleteItem(item)
      }
    }
  })
}

// 删除商品
async function deleteItem(item: CartItem) {
  try {
    // TODO: 调用真实API
    // await removeFromCart(item.id)
    const index = cartItems.value.findIndex(i => i.id === item.id)
    if (index > -1) {
      cartItems.value.splice(index, 1)
    }
    uni.showToast({ title: '删除成功', icon: 'success' })
  } catch (error) {
    console.error('删除失败', error)
  }
}

// 跳转商品详情
function goDetail(productId: number) {
  uni.navigateTo({ url: `/src/pages/product/detail?id=${productId}` })
}

// 去逛逛
function goToShop() {
  uni.switchTab({ url: '/src/pages/index/index' })
}

// 去结算
function goCheckout() {
  const selectedItems = cartItems.value.filter(item => item.selected)
  if (selectedItems.length === 0) {
    uni.showToast({ title: '请选择要结算的商品', icon: 'none' })
    return
  }

  // 跳转到确认订单页面，传递选中的购物车项ID
  const cartIds = selectedItems.map(item => item.id).join(',')
  uni.navigateTo({ url: `/src/pages/order/confirm?cart_ids=${cartIds}` })
}
</script>

<style lang="scss" scoped>
.cart-page {
  min-height: 100vh;
  background-color: #F5F5F5;
  padding-bottom: 120px;
}

.cart-list {
  padding: 12px;
  height: calc(100vh - 132px);
}

.loading, .empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 100px 20px;
}

.empty-icon {
  font-size: 64px;
  margin-bottom: 16px;
}

.empty-text {
  font-size: 18px;
  color: #8C8C8C;
  margin-bottom: 24px;
}

.go-shop-btn {
  width: 160px;
  height: 44px;
  line-height: 44px;
  background-color: #52C41A;
  color: #FFFFFF;
  font-size: 18px;
  border-radius: 22px;
  border: none;
}

.cart-card {
  background-color: #FFFFFF;
  border-radius: 12px;
  padding: 16px;
  margin-bottom: 12px;
  position: relative;
}

.cart-item {
  display: flex;
  align-items: flex-start;
}

.checkbox {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 10px;
  margin-right: 8px;
}

.checkbox-inner {
  width: 22px;
  height: 22px;
  border: 2px solid #D9D9D9;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 14px;
  color: #FFFFFF;
}

.checkbox-inner.checked {
  background-color: #52C41A;
  border-color: #52C41A;
}

.product-image {
  width: 90px;
  height: 90px;
  border-radius: 8px;
  margin-right: 12px;
}

.product-info {
  flex: 1;
  display: flex;
  flex-direction: column;
}

.product-name {
  font-size: 16px;
  font-weight: 500;
  color: #262626;
  line-height: 1.4;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  margin-bottom: 6px;
}

.product-seller {
  font-size: 14px;
  color: #8C8C8C;
  margin-bottom: 8px;
}

.price-row {
  display: flex;
  align-items: baseline;
  flex-wrap: wrap;
}

.product-price {
  font-size: 18px;
  font-weight: 600;
  color: #F5222D;
}

.product-unit {
  font-size: 12px;
  color: #8C8C8C;
  margin-left: 2px;
}

.original-price {
  font-size: 14px;
  color: #8C8C8C;
  text-decoration: line-through;
  margin-left: 8px;
}

.quantity-control {
  position: absolute;
  right: 16px;
  bottom: 16px;
  display: flex;
  align-items: center;
}

.qty-btn {
  width: 28px;
  height: 28px;
  padding: 0;
  margin: 0;
  background-color: #F5F5F5;
  border: none;
  border-radius: 4px;
  font-size: 18px;
  color: #262626;
  display: flex;
  align-items: center;
  justify-content: center;
}

.qty-btn[disabled] {
  color: #D9D9D9;
}

.qty-input {
  width: 50px;
  height: 28px;
  margin: 0 8px;
  text-align: center;
  font-size: 16px;
  background-color: #F5F5F5;
  border-radius: 4px;
}

.delete-btn {
  position: absolute;
  right: 16px;
  top: 16px;
  padding: 4px 12px;
  font-size: 14px;
  color: #8C8C8C;
}

.delete-btn:active {
  color: #F5222D;
}

.cart-footer {
  position: fixed;
  left: 0;
  right: 0;
  bottom: 0;
  height: 60px;
  background-color: #FFFFFF;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 16px;
  box-shadow: 0 -2px 8px rgba(0, 0, 0, 0.06);
  z-index: 100;
}

.select-all {
  display: flex;
  align-items: center;
}

.select-all-text {
  font-size: 16px;
  color: #262626;
  margin-left: 8px;
}

.footer-right {
  display: flex;
  align-items: center;
}

.total-info {
  display: flex;
  align-items: baseline;
  margin-right: 16px;
}

.total-label {
  font-size: 14px;
  color: #595959;
}

.total-price {
  font-size: 22px;
  font-weight: 600;
  color: #F5222D;
  margin-left: 4px;
}

.checkout-btn {
  min-width: 100px;
  height: 44px;
  line-height: 44px;
  padding: 0 20px;
  background-color: #52C41A;
  color: #FFFFFF;
  font-size: 18px;
  border-radius: 22px;
  border: none;
}

.checkout-btn[disabled] {
  background-color: #D9D9D9;
  color: #FFFFFF;
}
</style>
