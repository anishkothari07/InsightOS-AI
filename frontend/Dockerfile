# Build stage
FROM node:18-slim AS build

WORKDIR /app

# Copy dependency packages
COPY package.json package-lock.json* ./

# Install packages bypassing react 19 peer deps checks
RUN npm install --legacy-peer-deps

# Copy code
COPY . .

# Compile static assets
RUN npm run build

# Production server stage
FROM nginx:alpine

# Copy built assets
COPY --from=build /app/dist /usr/share/nginx/html

# Copy custom nginx config if needed, or rely on default
EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
