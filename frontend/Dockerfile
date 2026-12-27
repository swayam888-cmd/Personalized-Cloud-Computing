# Personalized Cloud Computing — Frontend Container Image
#
# Multi-stage build:
#   1. builder — compiles the React/Vite app into static assets
#   2. runtime — serves static assets via Nginx and proxies /api/ to backend
#
# Build standalone:  docker build -t cloud-frontend ./frontend
# Or via Compose:    docker compose up --build

# ─── Stage 1: Build Static Bundle ────────────────────────
FROM node:22-alpine AS builder

WORKDIR /app

# Copy lockfile first so npm install layer stays cached across code edits
COPY package.json package-lock.json ./
RUN npm ci

# Default to same-origin relative API URLs so Nginx proxies /api/ to backend
ARG VITE_API_URL=relative
ENV VITE_API_URL=${VITE_API_URL}

COPY . .
RUN npm run build

# ─── Stage 2: Nginx Production Server ────────────────────
FROM nginx:1.27-alpine

# Replace default site config with SPA routing + /api/ reverse proxy
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=builder /app/dist /usr/share/nginx/html

EXPOSE 80

HEALTHCHECK --interval=15s --timeout=5s --start-period=10s --retries=3 \
    CMD wget -q --spider http://127.0.0.1:80/nginx-health || exit 1

CMD ["nginx", "-g", "daemon off;"]
