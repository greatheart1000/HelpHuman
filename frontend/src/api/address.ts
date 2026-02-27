/**
 * 收货地址相关API
 */
import { get, post, put, del } from '@/utils/request'

/**
 * 地址信息接口
 */
export interface Address {
  id: number
  receiver_name: string
  receiver_phone: string
  province: string
  city: string
  district: string
  detail_address: string
  is_default: boolean
  tag?: string // 标签：家、公司等
  created_at: string
}

/**
 * 获取地址列表
 */
export function getAddressList() {
  return get<Address[]>('/addresses')
}

/**
 * 获取地址详情
 */
export function getAddressDetail(addressId: number) {
  return get<Address>(`/addresses/${addressId}`)
}

/**
 * 新增收货地址
 */
export function addAddress(data: {
  receiver_name: string
  receiver_phone: string
  province: string
  city: string
  district: string
  detail_address: string
  is_default?: boolean
  tag?: string
}) {
  return post('/addresses', data)
}

/**
 * 更新收货地址
 */
export function updateAddress(addressId: number, data: {
  receiver_name?: string
  receiver_phone?: string
  province?: string
  city?: string
  district?: string
  detail_address?: string
  is_default?: boolean
  tag?: string
}) {
  return put(`/addresses/${addressId}`, data)
}

/**
 * 删除收货地址
 */
export function deleteAddress(addressId: number) {
  return del(`/addresses/${addressId}`)
}

/**
 * 设为默认地址
 */
export function setDefaultAddress(addressId: number) {
  return put(`/addresses/${addressId}/default`)
}

/**
 * 获取默认地址
 */
export function getDefaultAddress() {
  return get<Address>('/addresses/default')
}

export default {
  getAddressList,
  getAddressDetail,
  addAddress,
  updateAddress,
  deleteAddress,
  setDefaultAddress,
  getDefaultAddress
}
