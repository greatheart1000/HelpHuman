/**
 * 订单相关API
 */
import { get, post } from '@/utils/request'

/**
 * 订单信息接口
 */
export interface Order {
  id: number
  order_no: string
  product_id: number
  product: {
    id: number
    title: string
    cover_image: string
    price: number
  }
  quantity: number
  total_amount: number
  freight_fee: number
  payable_amount: number
  status: 'pending' | 'paid' | 'shipped' | 'completed' | 'cancelled' | 'refunded'
  receiver_name: string
  receiver_phone: string
  receiver_address: string
  created_at: string
}

/**
 * 创建订单
 */
export function createOrder(data: {
  product_id: number
  quantity: number
  receiver_name: string
  receiver_phone: string
  receiver_address: string
}) {
  return post('/orders', data)
}

/**
 * 获取订单列表
 */
export function getOrderList(params: {
  page?: number
  page_size?: number
  status?: string
}) {
  return get('/orders', params)
}

/**
 * 获取订单详情
 */
export function getOrderDetail(orderId: number) {
  return get(`/orders/${orderId}`)
}

/**
 * 确认收货
 */
export function confirmReceipt(orderId: number) {
  return post(`/orders/${orderId}/confirm`)
}

/**
 * 申请退款
 */
export function applyRefund(orderId: number, reason: string) {
  return post(`/orders/${orderId}/refund`, { reason })
}

/**
 * 发货（卖家操作）
 */
export function shipOrder(orderId: number, trackingNumber: string, shippingCompany: string) {
  return post(`/orders/${orderId}/ship`, {
    tracking_number: trackingNumber,
    shipping_company: shippingCompany
  })
}

export default {
  createOrder,
  getOrderList,
  getOrderDetail,
  confirmReceipt,
  applyRefund,
  shipOrder
}
