# Web: Vite build -> nginx static + /api reverse-proxy to backend.
FROM node:22-slim AS build
RUN corepack enable && corepack prepare pnpm@9.15.0 --activate
WORKDIR /app
COPY pnpm-workspace.yaml package.json pnpm-lock.yaml ./
COPY packages ./packages
COPY apps/web ./apps/web
# Baked at build time (Vite reads VITE_* only during build).
ARG VITE_VOICE_TRANSPORT=livekit
ENV VITE_VOICE_TRANSPORT=$VITE_VOICE_TRANSPORT
RUN pnpm install --frozen-lockfile && pnpm --filter web run build

FROM nginx:stable-alpine
COPY apps/web/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/apps/web/dist /usr/share/nginx/html
EXPOSE 80
