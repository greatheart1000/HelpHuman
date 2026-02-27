<template>
  <view class="address-page">
    <!-- 地址列表 -->
    <scroll-view class="address-list" scroll-y>
      <view v-if="loading && addresses.length === 0" class="loading">
        <text>加载中...</text>
      </view>
      <view v-else-if="addresses.length === 0" class="empty">
        <text class="empty-icon">📍</text>
        <text class="empty-text">暂无收货地址</text>
      </view>
      <view v-else>
        <view
          class="address-card"
          v-for="addr in addresses"
          :key="addr.id"
          @tap="selectAddress(addr)"
        >
          <view class="address-content">
            <view class="address-header">
              <text class="receiver-name">{{ addr.receiver_name }}</text>
              <text class="receiver-phone">{{ formatPhone(addr.receiver_phone) }}</text>
              <view v-if="addr.tag" class="address-tag">{{ addr.tag }}</view>
              <view v-if="addr.is_default" class="default-tag">默认</view>
            </view>
            <view class="address-detail">
              <text>{{ addr.province }}{{ addr.city }}{{ addr.district }}{{ addr.detail_address }}</text>
            </view>
          </view>
          <view class="address-actions">
            <view class="action-item" @tap.stop="setDefault(addr)" v-if="!addr.is_default">
              <text class="action-icon">⭐</text>
              <text class="action-text">设为默认</text>
            </view>
            <view class="action-item" @tap.stop="editAddress(addr)">
              <text class="action-icon">✏️</text>
              <text class="action-text">编辑</text>
            </view>
            <view class="action-item delete" @tap.stop="confirmDelete(addr)">
              <text class="action-icon">🗑️</text>
              <text class="action-text">删除</text>
            </view>
          </view>
        </view>
      </view>
    </scroll-view>

    <!-- 新增地址按钮 -->
    <view class="add-btn-wrapper">
      <button class="add-btn" @tap="showAddForm">
        <text class="add-icon">+</text>
        <text>新增收货地址</text>
      </button>
    </view>

    <!-- 新增/编辑地址弹窗 -->
    <view class="popup-mask" v-if="showForm" @tap="closeForm"></view>
    <view class="popup-content" v-if="showForm">
      <view class="popup-header">
        <text class="popup-title">{{ editingAddress ? '编辑地址' : '新增地址' }}</text>
        <text class="popup-close" @tap="closeForm">×</text>
      </view>
      <scroll-view class="popup-body" scroll-y>
        <view class="form-item">
          <text class="form-label"><text class="required">*</text>收货人</text>
          <input class="form-input" v-model="formData.receiver_name" placeholder="请输入收货人姓名" />
        </view>
        <view class="form-item">
          <text class="form-label"><text class="required">*</text>手机号</text>
          <input class="form-input" v-model="formData.receiver_phone" type="number" placeholder="请输入手机号" maxlength="11" />
        </view>
        <view class="form-item">
          <text class="form-label"><text class="required">*</text>所在地区</text>
          <picker
            mode="region"
            :value="[formData.province, formData.city, formData.district]"
            @change="onRegionChange"
          >
            <view class="form-picker">
              <text v-if="formData.province">{{ formData.province }} {{ formData.city }} {{ formData.district }}</text>
              <text v-else class="placeholder">请选择省/市/区</text>
              <text class="picker-arrow">></text>
            </view>
          </picker>
        </view>
        <view class="form-item">
          <text class="form-label"><text class="required">*</text>详细地址</text>
          <textarea class="form-textarea" v-model="formData.detail_address" placeholder="请输入详细地址，如楼栋门牌号等" :maxlength="100" />
        </view>
        <view class="form-item">
          <text class="form-label">地址标签</text>
          <view class="tag-list">
            <view
              class="tag-item"
              :class="{ active: formData.tag === tag }"
              v-for="tag in tagOptions"
              :key="tag"
              @tap="selectTag(tag)"
            >
              {{ tag }}
            </view>
          </view>
        </view>
        <view class="form-item switch-item">
          <text class="form-label">设为默认地址</text>
          <switch :checked="formData.is_default" @change="onDefaultChange" color="#52C41A" />
        </view>
      </scroll-view>
      <view class="popup-footer">
        <button class="cancel-btn" @tap="closeForm">取消</button>
        <button class="submit-btn" @tap="submitForm">保存</button>
      </view>
    </view>
  </view>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import {
  getAddressList,
  addAddress,
  updateAddress,
  deleteAddress,
  setDefaultAddress
} from '@/api/address'
import type { Address } from '@/api/address'

// 接收参数：是否为选择地址模式
const props = defineProps<{
  selectMode?: boolean
}>()

const emit = defineEmits<{
  (e: 'select', address: Address): void
}>()

const addresses = ref<Address[]>([])
const loading = ref(false)
const showForm = ref(false)
const editingAddress = ref<Address | null>(null)

const tagOptions = ['家', '公司', '学校']

const formData = reactive({
  receiver_name: '',
  receiver_phone: '',
  province: '',
  city: '',
  district: '',
  detail_address: '',
  is_default: false,
  tag: ''
})

onMounted(() => {
  loadAddressList()
})

// 加载地址列表
async function loadAddressList() {
  loading.value = true
  try {
    // TODO: 调用真实API
    // const res = await getAddressList()
    // addresses.value = res.data

    // 模拟数据
    setTimeout(() => {
      addresses.value = [
        {
          id: 1,
          receiver_name: '张三',
          receiver_phone: '13800138001',
          province: '北京市',
          city: '北京市',
          district: '朝阳区',
          detail_address: '建国路88号SOHO现代城A座1201室',
          is_default: true,
          tag: '公司',
          created_at: '2026-01-01 10:00:00'
        },
        {
          id: 2,
          receiver_name: '张三',
          receiver_phone: '13800138002',
          province: '山东省',
          city: '烟台市',
          district: '芝罘区',
          detail_address: '幸福街道幸福小区5号楼3单元201',
          is_default: false,
          tag: '家',
          created_at: '2026-02-01 14:30:00'
        }
      ]
      loading.value = false
    }, 500)
  } catch (error) {
    console.error('加载地址列表失败', error)
    loading.value = false
  }
}

// 格式化手机号
function formatPhone(phone: string) {
  if (phone && phone.length === 11) {
    return `${phone.slice(0, 3)}****${phone.slice(7)}`
  }
  return phone
}

// 选择地址（选择模式下）
function selectAddress(addr: Address) {
  if (props.selectMode) {
    emit('select', addr)
    uni.navigateBack()
  }
}

// 显示新增表单
function showAddForm() {
  editingAddress.value = null
  resetForm()
  showForm.value = true
}

// 编辑地址
function editAddress(addr: Address) {
  editingAddress.value = addr
  Object.assign(formData, {
    receiver_name: addr.receiver_name,
    receiver_phone: addr.receiver_phone,
    province: addr.province,
    city: addr.city,
    district: addr.district,
    detail_address: addr.detail_address,
    is_default: addr.is_default,
    tag: addr.tag || ''
  })
  showForm.value = true
}

// 关闭表单
function closeForm() {
  showForm.value = false
  resetForm()
}

// 重置表单
function resetForm() {
  Object.assign(formData, {
    receiver_name: '',
    receiver_phone: '',
    province: '',
    city: '',
    district: '',
    detail_address: '',
    is_default: false,
    tag: ''
  })
}

// 地区选择变化
function onRegionChange(e: any) {
  const [province, city, district] = e.detail.value
  formData.province = province
  formData.city = city
  formData.district = district
}

// 选择标签
function selectTag(tag: string) {
  formData.tag = formData.tag === tag ? '' : tag
}

// 设为默认开关
function onDefaultChange(e: any) {
  formData.is_default = e.detail.value
}

// 表单验证
function validateForm(): boolean {
  if (!formData.receiver_name.trim()) {
    uni.showToast({ title: '请输入收货人姓名', icon: 'none' })
    return false
  }
  if (!/^1\d{10}$/.test(formData.receiver_phone)) {
    uni.showToast({ title: '请输入正确的手机号', icon: 'none' })
    return false
  }
  if (!formData.province || !formData.city || !formData.district) {
    uni.showToast({ title: '请选择所在地区', icon: 'none' })
    return false
  }
  if (!formData.detail_address.trim()) {
    uni.showToast({ title: '请输入详细地址', icon: 'none' })
    return false
  }
  return true
}

// 提交表单
async function submitForm() {
  if (!validateForm()) return

  try {
    if (editingAddress.value) {
      // 编辑
      // TODO: 调用真实API
      // await updateAddress(editingAddress.value.id, formData)
      const index = addresses.value.findIndex(a => a.id === editingAddress.value!.id)
      if (index > -1) {
        addresses.value[index] = { ...addresses.value[index], ...formData }
        if (formData.is_default) {
          addresses.value.forEach(a => {
            if (a.id !== editingAddress.value!.id) {
              a.is_default = false
            }
          })
        }
      }
      uni.showToast({ title: '修改成功', icon: 'success' })
    } else {
      // 新增
      // TODO: 调用真实API
      // const res = await addAddress(formData)
      const newAddress: Address = {
        id: Date.now(),
        ...formData,
        created_at: new Date().toISOString()
      }
      if (formData.is_default) {
        addresses.value.forEach(a => {
          a.is_default = false
        })
      }
      addresses.value.unshift(newAddress)
      uni.showToast({ title: '添加成功', icon: 'success' })
    }
    closeForm()
  } catch (error) {
    console.error('保存地址失败', error)
  }
}

// 设为默认
async function setDefault(addr: Address) {
  try {
    // TODO: 调用真实API
    // await setDefaultAddress(addr.id)
    addresses.value.forEach(a => {
      a.is_default = a.id === addr.id
    })
    uni.showToast({ title: '设置成功', icon: 'success' })
  } catch (error) {
    console.error('设置默认地址失败', error)
  }
}

// 确认删除
function confirmDelete(addr: Address) {
  uni.showModal({
    title: '提示',
    content: '确定要删除该地址吗？',
    success: async (res) => {
      if (res.confirm) {
        await deleteAddr(addr)
      }
    }
  })
}

// 删除地址
async function deleteAddr(addr: Address) {
  try {
    // TODO: 调用真实API
    // await deleteAddress(addr.id)
    const index = addresses.value.findIndex(a => a.id === addr.id)
    if (index > -1) {
      addresses.value.splice(index, 1)
    }
    uni.showToast({ title: '删除成功', icon: 'success' })
  } catch (error) {
    console.error('删除地址失败', error)
  }
}
</script>

<style lang="scss" scoped>
.address-page {
  min-height: 100vh;
  background-color: #F5F5F5;
  padding-bottom: 80px;
}

.address-list {
  padding: 12px;
  height: calc(100vh - 92px);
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
}

.address-card {
  background-color: #FFFFFF;
  border-radius: 12px;
  padding: 16px;
  margin-bottom: 12px;
}

.address-content {
  padding-bottom: 12px;
  border-bottom: 1px solid #F0F0F0;
}

.address-header {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  margin-bottom: 8px;
}

.receiver-name {
  font-size: 18px;
  font-weight: 500;
  color: #262626;
  margin-right: 12px;
}

.receiver-phone {
  font-size: 16px;
  color: #595959;
  margin-right: 12px;
}

.address-tag {
  padding: 2px 8px;
  background-color: #E6F7FF;
  color: #1890FF;
  font-size: 12px;
  border-radius: 4px;
  margin-right: 8px;
}

.default-tag {
  padding: 2px 8px;
  background-color: #F6FFED;
  color: #52C41A;
  font-size: 12px;
  border-radius: 4px;
}

.address-detail {
  font-size: 15px;
  color: #595959;
  line-height: 1.5;
}

.address-actions {
  display: flex;
  padding-top: 12px;
}

.action-item {
  display: flex;
  align-items: center;
  margin-right: 24px;
}

.action-icon {
  font-size: 14px;
  margin-right: 4px;
}

.action-text {
  font-size: 14px;
  color: #595959;
}

.action-item.delete .action-text {
  color: #F5222D;
}

.add-btn-wrapper {
  position: fixed;
  left: 0;
  right: 0;
  bottom: 0;
  padding: 12px 16px;
  background-color: #FFFFFF;
  box-shadow: 0 -2px 8px rgba(0, 0, 0, 0.06);
}

.add-btn {
  width: 100%;
  height: 48px;
  display: flex;
  align-items: center;
  justify-content: center;
  background-color: #52C41A;
  color: #FFFFFF;
  font-size: 18px;
  border-radius: 24px;
  border: none;
}

.add-icon {
  font-size: 24px;
  margin-right: 8px;
}

/* 弹窗样式 */
.popup-mask {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background-color: rgba(0, 0, 0, 0.5);
  z-index: 200;
}

.popup-content {
  position: fixed;
  left: 0;
  right: 0;
  bottom: 0;
  max-height: 85vh;
  background-color: #FFFFFF;
  border-radius: 16px 16px 0 0;
  z-index: 201;
  display: flex;
  flex-direction: column;
}

.popup-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px;
  border-bottom: 1px solid #F0F0F0;
}

.popup-title {
  font-size: 18px;
  font-weight: 500;
  color: #262626;
}

.popup-close {
  font-size: 28px;
  color: #8C8C8C;
  line-height: 1;
}

.popup-body {
  flex: 1;
  padding: 16px;
  max-height: 60vh;
  overflow-y: auto;
}

.form-item {
  margin-bottom: 20px;
}

.form-label {
  display: block;
  font-size: 15px;
  color: #262626;
  margin-bottom: 8px;
}

.required {
  color: #F5222D;
  margin-right: 4px;
}

.form-input {
  width: 100%;
  height: 44px;
  padding: 0 12px;
  background-color: #F5F5F5;
  border-radius: 8px;
  font-size: 16px;
}

.form-picker {
  width: 100%;
  height: 44px;
  padding: 0 12px;
  background-color: #F5F5F5;
  border-radius: 8px;
  font-size: 16px;
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.placeholder {
  color: #BFBFBF;
}

.picker-arrow {
  color: #BFBFBF;
}

.form-textarea {
  width: 100%;
  height: 80px;
  padding: 12px;
  background-color: #F5F5F5;
  border-radius: 8px;
  font-size: 16px;
}

.tag-list {
  display: flex;
  gap: 12px;
}

.tag-item {
  padding: 8px 20px;
  background-color: #F5F5F5;
  border-radius: 20px;
  font-size: 14px;
  color: #595959;
}

.tag-item.active {
  background-color: #52C41A;
  color: #FFFFFF;
}

.switch-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.switch-item .form-label {
  margin-bottom: 0;
}

.popup-footer {
  display: flex;
  padding: 16px;
  border-top: 1px solid #F0F0F0;
}

.cancel-btn, .submit-btn {
  flex: 1;
  height: 44px;
  font-size: 16px;
  border-radius: 22px;
  border: none;
}

.cancel-btn {
  background-color: #F5F5F5;
  color: #595959;
  margin-right: 12px;
}

.submit-btn {
  background-color: #52C41A;
  color: #FFFFFF;
}
</style>
