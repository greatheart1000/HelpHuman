/**
 * 农产品相关API
 */
import { get, post, put, del, upload } from '@/utils/request'

/**
 * 商品信息接口
 */
export interface Product {
  id: number
  title: string
  description: string
  story: string
  images: string[]
  video_url?: string
  price: number
  original_price?: number
  stock: number
  unit: string
  sold_count: number
  location: string
  category_id: number
  seller: {
    id: number
    nickname: string
    avatar: string
    credit_score: number
    is_verified: boolean
  }
  ai_generated_copy?: {
    wechat: string
    xiaohongshu: string
  }
  created_at: string
}

/**
 * 发布商品 (AI辅助)
 */
export function publishProduct(data: {
  images: string[]
  voice_url?: string
  category_id: number
  price: number
  stock: number
  unit: string
  origin_province: string
  origin_city: string
  origin_address: string
}) {
  return post('/products', data)
}

/**
 * 上传商品图片
 */
export function uploadProductImage(filePath: string) {
  return upload('/products/upload-image', filePath)
}

/**
 * 上传语音描述
 */
export function uploadVoice(filePath: string) {
  return upload('/products/upload-voice', filePath)
}

/**
 * 浏览商品列表
 */
export function getProductList(params: {
  page?: number
  page_size?: number
  category_id?: number
  province?: string
  sort?: 'price_asc' | 'price_desc' | 'distance' | 'hot'
  keyword?: string
}) {
  return get('/products', params)
}

/**
 * 获取商品详情
 */
export function getProductDetail(id: number) {
  return get(`/products/${id}`)
}

/**
 * 更新商品信息
 */
export function updateProduct(id: number, data: any) {
  return put(`/products/${id}`, data)
}

/**
 * 下架商品
 */
export function offlineProduct(id: number) {
  return post(`/products/${id}/offline`)
}

/**
 * 获取我的发布列表
 */
export function getMyProducts(params: {
  page?: number
  page_size?: number
  status?: string
}) {
  return get('/products/my', params)
}

/**
 * AI识别商品类型
 */
export function recognizeProduct(filePath: string) {
  return upload('/products/recognize', filePath)
}

/**
 * 获取AI生成的商品描述
 */
export function getAIDescription(params: {
  images: string[]
  voice_text?: string
  category_id?: number
}) {
  return post('/products/ai-description', params)
}

/**
 * 获取定价建议
 */
export function getPriceSuggestion(params: {
  category_id: number
  quality?: string
  user_price?: number
}) {
  return post('/products/price-suggestion', params)
}

export default {
  publishProduct,
  uploadProductImage,
  uploadVoice,
  getProductList,
  getProductDetail,
  updateProduct,
  offlineProduct,
  getMyProducts,
  recognizeProduct,
  getAIDescription,
  getPriceSuggestion
}
