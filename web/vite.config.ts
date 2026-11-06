import vue from "@vitejs/plugin-vue";
import { defineConfig } from "vite";

// 开发态：后端固定起在 8731，前端 5173 通过 proxy 调 /api/v1。
// 打包态：构建产物由 FastAPI 以静态文件挂载，路由用 hash 模式。
export default defineConfig({
  plugins: [vue()],
  server: {
    port: 5173,
    proxy: {
      "/api": { target: "http://127.0.0.1:8731", changeOrigin: true },
    },
  },
  build: { outDir: "dist", emptyOutDir: true },
});
