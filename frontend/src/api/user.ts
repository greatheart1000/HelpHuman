/**
 * 用户相关API
 */
import { get, post } from '@/utils/request'

/**
 * 发送验证码
 */
export function sendSmsCode(phone: string, type: 'login' | 'register' | 'reset_password' = 'login') {
  return post('/auth/sms-code', { phone, type })
}

/**
 * 手机号登录/注册
 */
export function loginWithPhone(phone: string, code: string) {
  return post('/auth/login', { phone, code })
}

/**
 * 微信登录
 */
export function loginWithWechat(code: string) {
  return post('/auth/wechat-login', { code })
}

/**
 * 实名认证
 */
export function verifyRealName(realName: string, idCard: string) {
  return post('/user/verify', { real_name: realName, id_card: idCard })
}

/**
 * 获取用户信息
 */
export function getUserInfo() {
  return get('/user/info')
}

/**
 * 更新用户信息
 */
export function updateUserInfo(data: any) {
  return post('/user/update', data)
}

/**
 * 上传头像
 */
export function uploadAvatar(filePath: string) {
  return upload('/user/avatar', filePath)
}

export default {
  sendSmsCode,
  loginWithPhone,
  loginWithWechat,
  verifyRealName,
  getUserInfo,
  updateUserInfo,
  uploadAvatar
}
