<template>
  <view class="orders-page">
    <!-- 订单状态切换 -->
    <view class="order-tabs">
      <view
        class="tab-item"
        v-for="tab in tabs"
        :key="tab.key"
        :class="{ active: currentTab === tab.key }"
        @tap="switchTab(tab.key)"
      >
        <text class="tab-text">{{ tab.label }}</text>
        <view class="tab-badge" v-if="tab.count > 0">{{ tab.count }}</view>
      </view>
    </view>

    <!-- 订单列表 -->
    <scroll-view class="order-list" scroll-y @scrolltolower="loadMore">
      <view v-if="loading && orders.length === 0" class="loading">
        <text>加载中...</text>
      </view>
      <view v-else-if="orders.length === 0" class="empty">
        <text class="empty-icon">📦</text>
        <text class="empty-text">暂无订单</text>
      </view>
      <view v-else>
        <view class="order-card" v-for="order in orders" :key="order.id" @tap="goDetail(order.id)">
          <view class="order-header">
            <text class="order-no">订单号: {{ order.orderNo }}</text>
            <text class="order-status" :class="'status-' + order.status">
              {{ getStatusText(order.status) }}
            </text>
          </view>
          <view class="order-products">
            <image class="product-image" :src="order.productImage" mode="aspectFill" />
            <view class="product-info">
              <text class="product-name">{{ order.productName }}</text>
              <text class="product-spec">{{ order.quantity }}斤 × ¥{{ order.price }}</text>
            </view>
          </view>
          <view class="order-footer">
            <text class="order-amount">共 ¥{{ order.totalAmount }}</text>
            <view class="order-actions">
              <button
                v-if="order.status === 'paid'"
                class="action-btn primary"
                @tap.stop="shipOrder(order.id)"
              >
                去发货
              </button>
              <button
                v-if="order.status === 'shipped'"
                class="action-btn"
                @tap.stop="viewLogistics(order.id)"
              >
                查看物流
              </button>
              <button
                v-if="order.status === 'shipped'"
                class="action-btn primary"
                @tap.stop="confirmReceipt(order.id)"
              >
                确认收货
              </button>
            </view>
          </view>
        </view>
      </view>
    </scroll-view>
  </view>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'

interface Order {
  id: number
  orderNo: string
  status: string
  productName: string
  productImage: string
  quantity: number
  price: string
  totalAmount: string
}

const tabs = ref([
  { key: 'all', label: '全部', count: 0 },
  { key: 'pending', label: '待付款', count: 0 },
  { key: 'paid', label: '待发货', count: 1 },
  { key: 'shipped', label: '待收货', count: 0 },
  { key: 'completed', label: '已完成', count: 5 }
])

const currentTab = ref('all')
const orders = ref<Order[]>([])
const loading = ref(false)
const page = ref(1)
const hasMore = ref(true)

onMounted(() => {
  loadOrders()
})

function switchTab(key: string) {
  currentTab.value = key
  page.value = 1
  orders.value = []
  loadOrders()
}

function loadOrders() {
  loading.value = true
  // TODO: 调用API获取订单
  setTimeout(() => {
    orders.value = [
      {
        id: 1,
        orderNo: '2026022712345678',
        status: 'paid',
        productName: '烟台红富士苹果',
        productImage: '/static/images/apple.jpg',
        quantity: 10,
        price: '29.9',
        totalAmount: '299.00'
      },
      {
        id: 2,
        orderNo: '2026022687654321',
        status: 'completed',
        productName: '散养土鸡蛋',
        productImage: '/static/images/egg.jpg',
        quantity: 5,
        price: '35',
        totalAmount: '175.00'
      }
    ]
    loading.value = false
  }, 500)
}

function loadMore() {
  if (!hasMore.value || loading.value) return
  page.value++
  loadOrders()
}

function getStatusText(status: string): string {
  const statusMap: Record<string, string> = {
    pending: '待付款',
    paid: '待发货',
    shipped: '待收货',
    completed: '已完成',
    refunded: '已退款',
    cancelled: '已取消'
  }
  return statusMap[status] || status
}

function goDetail(id: number) {
  uni.navigateTo({ url: `/src/pages/order/detail?id=${id}` })
}

function shipOrder(id: number) {
  uni.navigateTo({ url: `/src/pages/order/ship?id=${id}` })
}

function viewLogistics(id: number) {
  uni.navigateTo({ url: `/src/pages/order/logistics?id=${id}` })
}

function confirmReceipt(id: number) {
  uni.showModal({
    title: '确认收货',
    content: '确认已收到货物？',
    success: (res) => {
      if (res.confirm) {
        // TODO: 调用API确认收货
        uni.showToast({ title: '确认成功', icon: 'success' })
        loadOrders()
      }
    }
  })
}
</script>

<style lang="scss" scoped>
.orders-page {
  min-height: 100vh;
  background-color: #F5F5F5;
}

.order-tabs {
  display: flex;
  background-color: #FFFFFF;
  position: sticky;
  top: 0;
  z-index: 100;
}

.tab-item {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  height: 48px;
  position: relative;
}

.tab-text {
  font-size: 18px;
  color: #595959;
}

.tab-item.active .tab-text {
  color: #52C41A;
  font-weight: 500;
}

.tab-item.active::after {
  content: '';
  position: absolute;
  bottom: 0;
  left: 50%;
  transform: translateX(-50%);
  width: 32px;
  height: 3px;
  background-color: #52C41A;
  border-radius: 2px;
}

.tab-badge {
  position: absolute;
  top: 8px;
  margin-left: 4px;
  min-width: 18px;
  height: 18px;
  padding: 0 6px;
  background-color: #F5222D;
  border-radius: 9px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.tab-badge::after {
  content: attr(data-count);
  font-size: 12px;
  color: #FFFFFF;
}

.order-list {
  padding: 12px;
  height: calc(100vh - 48px);
}

.loading, .empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 60px 20px;
}

.empty-icon {
  font-size: 48px;
  margin-bottom: 16px;
}

.empty-text {
  font-size: 18px;
  color: #8C8C8C;
}

.order-card {
  background-color: #FFFFFF;
  border-radius: 12px;
  padding: 16px;
  margin-bottom: 12px;
}

.order-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
  padding-bottom: 12px;
  border-bottom: 1px solid #F0F0F0;
}

.order-no {
  font-size: 16px;
  color: #8C8C8C;
}

.order-status {
  font-size: 18px;
  font-weight: 500;
}

.status-pending { color: #FA8C16; }
.status-paid { color: #1890FF; }
.status-shipped { color: #52C41A; }
.status-completed { color: #52C41A; }
.status-refunded { color: #8C8C8C; }
.status-cancelled { color: #8C8C8C; }

.order-products {
  display: flex;
  margin-bottom: 12px;
}

.product-image {
  width: 80px;
  height: 80px;
  border-radius: 8px;
  margin-right: 12px;
}

.product-info {
  flex: 1;
  display: flex;
  flex-direction: column;
  justify-content: center;
}

.product-name {
  font-size: 18px;
  font-weight: 500;
  color: #262626;
  margin-bottom: 8px;
}

.product-spec {
  font-size: 16px;
  color: #8C8C8C;
}

.order-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.order-amount {
  font-size: 20px;
  font-weight: 500;
  color: #F5222D;
}

.order-actions {
  display: flex;
  gap: 8px;
}

.action-btn {
  min-width: 80px;
  height: 36px;
  padding: 0 16px;
  font-size: 16px;
  border: 1px solid #D9D9D9;
  border-radius: 18px;
  background-color: #FFFFFF;
  color: #595959;
}

.action-btn.primary {
  background-color: #52C41A;
  color: #FFFFFF;
  border: none;
}
</style>
