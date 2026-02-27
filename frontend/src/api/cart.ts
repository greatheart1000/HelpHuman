/**
 * 购物车相关API
 */
import { get, post, put, del } from '@/utils/request'

/**
 * 购物车商品信息接口
 */
export interface CartItem {
  id: number
  product_id: number
  product: {
    id: number
    title: string
    cover_image: string
    price: number
    original_price?: number
    stock: number
    unit: string
    seller: {
      id: number
      nickname: string
    }
  }
  quantity: number
  selected: boolean
  created_at: string
}

/**
 * 获取购物车列表
 */
export function getCartList() {
  return get<CartItem[]>('/cart')
}

/**
 * 添加商品到购物车
 */
export function addToCart(data: {
  product_id: number
  quantity: number
}) {
  return post('/cart', data)
}

/**
 * 更新购物车商品数量
 */
export function updateCartQuantity(cartId: number, quantity: number) {
  return put(`/cart/${cartId}`, { quantity })
}

/**
 * 删除购物车商品
 */
export function removeFromCart(cartId: number) {
  return del(`/cart/${cartId}`)
}

/**
 * 批量删除购物车商品
 */
export function batchRemoveFromCart(cartIds: number[]) {
  return del('/cart/batch', { cart_ids: cartIds })
}

/**
 * 选中/取消选中商品
 */
export function toggleCartItemSelect(cartId: number, selected: boolean) {
  return put(`/cart/${cartId}/select`, { selected })
}

/**
 * 全选/取消全选
 */
export function toggleAllSelect(selected: boolean) {
  return put('/cart/select-all', { selected })
}

/**
 * 获取购物车商品数量
 */
export function getCartCount() {
  return get<{ count: number }>('/cart/count')
}

/**
 * 结算购物车商品
 */
export function checkoutCart(data: {
  cart_ids: number[]
  address_id: number
  remark?: string
}) {
  return post('/cart/checkout', data)
}

export default {
  getCartList,
  addToCart,
  updateCartQuantity,
  removeFromCart,
  batchRemoveFromCart,
  toggleCartItemSelect,
  toggleAllSelect,
  getCartCount,
  checkoutCart
}
