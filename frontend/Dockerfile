# Interface web (Vite + React 19). Estágios:
#   dev  -> servidor Vite com HMR e proxy para a API (usado pelo docker compose)
#   prod -> build estático servido pelo nginx, que também encaminha /api ao backend
FROM node:22-alpine AS base
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .

FROM base AS dev
EXPOSE 5173
CMD ["npm", "run", "dev"]

FROM base AS build
RUN npm run build

FROM nginx:1.27-alpine AS prod
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
