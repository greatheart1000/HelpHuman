import { defineConfig, loadEnv } from 'vite'
import uni from '@dcloudio/vite-plugin-uni'

export default defineConfig(({ mode }) => {
  // 加载环境变量
  const env = loadEnv(mode, process.cwd() + '/..')

  return {
    plugins: [uni()],
    server: {
      port: 3000,
      host: '0.0.0.0',
      // 代理配置 (可选，用于解决跨域问题)
      proxy: {
        '/v1': {
          target: env.VITE_API_BASE_URL || 'http://localhost:8080',
          changeOrigin: true
        }
      }
    },
    build: {
      // 生产环境移除 console
      terserOptions: {
        compress: {
          drop_console: true,
          drop_debugger: true
        }
      }
    },
    // 环境变量定义
    define: {
      'import.meta.env.VITE_API_BASE_URL': JSON.stringify(env.VITE_API_BASE_URL || 'http://localhost:8080/v1'),
      'import.meta.env.VITE_WS_URL': JSON.stringify(env.VITE_WS_URL || 'ws://localhost:8080/ws'),
      'import.meta.env.VITE_DEBUG': JSON.stringify(env.VITE_DEBUG || 'true')
    }
  }
})
