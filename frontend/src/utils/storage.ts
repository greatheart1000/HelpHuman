/**
 * 本地存储工具
 * 封装uni.setStorage和uni.getStorage，支持类型安全
 */

/**
 * 存储键枚举
 */
export enum StorageKey {
  TOKEN = 'token',
  USER_INFO = 'user_info',
  LOCATION = 'location',
  CART = 'cart',
  SEARCH_HISTORY = 'search_history',
  VOICE_SETTINGS = 'voice_settings'
}

/**
 * 设置存储
 * @param key 键
 * @param value 值
 */
export function setStorage<T = any>(key: StorageKey | string, value: T): void {
  try {
    uni.setStorageSync(key, JSON.stringify(value))
  } catch (error) {
    console.error('存储失败', error)
  }
}

/**
 * 获取存储
 * @param key 键
 * @param defaultValue 默认值
 * @returns 值
 */
export function getStorage<T = any>(key: StorageKey | string, defaultValue?: T): T | null {
  try {
    const value = uni.getStorageSync(key)
    if (!value) {
      return defaultValue ?? null
    }
    return JSON.parse(value) as T
  } catch (error) {
    console.error('读取存储失败', error)
    return defaultValue ?? null
  }
}

/**
 * 删除存储
 * @param key 键
 */
export function removeStorage(key: StorageKey | string): void {
  try {
    uni.removeStorageSync(key)
  } catch (error) {
    console.error('删除存储失败', error)
  }
}

/**
 * 清空所有存储
 */
export function clearStorage(): void {
  try {
    uni.clearStorageSync()
  } catch (error) {
    console.error('清空存储失败', error)
  }
}

/**
 * 获取存储信息
 * @returns 存储信息
 */
export function getStorageInfo() {
  try {
    return uni.getStorageInfoSync()
  } catch (error) {
    console.error('获取存储信息失败', error)
    return null
  }
}

/**
 * Token管理
 */
export const tokenStorage = {
  set(token: string) {
    setStorage(StorageKey.TOKEN, token)
  },
  get(): string | null {
    return getStorage<string>(StorageKey.TOKEN)
  },
  remove() {
    removeStorage(StorageKey.TOKEN)
  }
}

/**
 * 用户信息管理
 */
export const userInfoStorage = {
  set(info: any) {
    setStorage(StorageKey.USER_INFO, info)
  },
  get(): any | null {
    return getStorage(StorageKey.USER_INFO)
  },
  remove() {
    removeStorage(StorageKey.USER_INFO)
  }
}

/**
 * 位置信息管理
 */
export const locationStorage = {
  set(location: { latitude: number; longitude: number; province?: string; city?: string }) {
    setStorage(StorageKey.LOCATION, location)
  },
  get(): { latitude: number; longitude: number; province?: string; city?: string } | null {
    return getStorage(StorageKey.LOCATION)
  },
  remove() {
    removeStorage(StorageKey.LOCATION)
  }
}

export default {
  setStorage,
  getStorage,
  removeStorage,
  clearStorage,
  getStorageInfo,
  tokenStorage,
  userInfoStorage,
  locationStorage
}
