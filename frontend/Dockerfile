# frontend/Dockerfile
FROM node:22-alpine AS builder
WORKDIR /app
COPY frontend/package.json frontend/pnpm-lock.yaml ./
RUN corepack enable && pnpm install --frozen-lockfile
COPY frontend/. .
ARG VITE_API_BASE_URL=/api
ARG VITE_API_KEY_HEADER=X-API-Key
ARG VITE_HTTP_TIMEOUT_MS=15000
ENV VITE_API_BASE_URL=${VITE_API_BASE_URL}
ENV VITE_API_KEY_HEADER=${VITE_API_KEY_HEADER}
ENV VITE_HTTP_TIMEOUT_MS=${VITE_HTTP_TIMEOUT_MS}
RUN pnpm build

FROM nginx:1.27-alpine
WORKDIR /usr/share/nginx/html
COPY --from=builder /app/dist/ /usr/share/nginx/html/
COPY deploy/nginx/nginx.conf /etc/nginx/templates/default.conf.template
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
