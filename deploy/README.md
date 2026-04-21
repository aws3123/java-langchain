# Production Deploy Assets

- `docker-compose.prod.yml`: 生产单机编排文件
- `.env.prod.example`: 变量模板（复制为 `.env.prod`）
- `nginx/nginx.conf`: 前端静态与 API 反向代理

快速启动：
1. `cp deploy/.env.prod.example deploy/.env.prod`
2. 修改 `deploy/.env.prod` 中所有 `replace-me`
3. `docker compose --env-file deploy/.env.prod -f deploy/docker-compose.prod.yml up -d --build`
