<template>
  <el-container style="height: 100vh;">
    <!-- 顶部导航 -->
    <el-header style="background-color: #409eff; color: #fff; padding: 0 20px; display: flex; justify-content: space-between; align-items: center;">
      <div>住院管理系统 - 管理员端</div>
      <el-button type="text" style="color: #fff;" @click="handleLogout">退出登录</el-button>
    </el-header>
    <el-container>
      <!-- 左侧菜单 -->
      <el-aside width="200px" style="background-color: #f5f5f5;">
        <el-menu :default-active="activeMenu" router>
          <el-menu-item index="/admin/add-patient">新建患者</el-menu-item>
          <el-menu-item index="/admin/patient-manage">患者信息管理</el-menu-item>
          <el-menu-item index="/admin/discharge-manage">出院管理</el-menu-item>
        </el-menu>
      </el-aside>
      <!-- 主内容区（显示子页面） -->
      <el-main>
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useRouter } from 'vue-router'
import { logout } from '@/api/login'

const router = useRouter()
const activeMenu = ref('/admin/add-patient') // 默认选中「新建患者」

// 退出登录
const handleLogout = async () => {
  try {
    await ElMessageBox.confirm('确定退出？', '提示')
    await logout()
    localStorage.clear() // 清空登录态
    router.push('/login')
    ElMessage.success('退出成功！')
  } catch (err) {
    ElMessage.info('取消退出')
  }
}
</script>