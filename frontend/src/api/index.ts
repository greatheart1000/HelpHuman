/**
 * API统一导出
 */
export * as userApi from './user'
export * as productApi from './product'
export * as orderApi from './order'
export * as cartApi from './cart'
export * as addressApi from './address'

// 上传函数的补充导出
import { upload } from '@/utils/request'
export { upload }

export default {
  user: require('./user').default,
  product: require('./product').default,
  order: require('./order').default,
  cart: require('./cart').default,
  address: require('./address').default
}
