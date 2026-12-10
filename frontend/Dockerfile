# Production image for the Next.js frontend (multi-stage build).
# Stage 1 installs deps + builds; stage 2 contains ONLY the standalone server,
# so the final image is small and has no build tools.

FROM node:22-alpine AS build
WORKDIR /app

# NEXT_PUBLIC_* values are baked into the JavaScript at BUILD time,
# so they must be passed as build arguments (they are public anyway).
ARG NEXT_PUBLIC_SUPABASE_URL
ARG NEXT_PUBLIC_SUPABASE_ANON_KEY
ARG NEXT_PUBLIC_API_URL=/api
ENV NEXT_PUBLIC_SUPABASE_URL=$NEXT_PUBLIC_SUPABASE_URL \
    NEXT_PUBLIC_SUPABASE_ANON_KEY=$NEXT_PUBLIC_SUPABASE_ANON_KEY \
    NEXT_PUBLIC_API_URL=$NEXT_PUBLIC_API_URL \
    NEXT_TELEMETRY_DISABLED=1

# Copy package files first: Docker caches this layer, so `npm ci` only re-runs
# when dependencies change, not on every code edit.
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM node:22-alpine AS run
WORKDIR /app
ENV NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 PORT=3000 HOSTNAME=0.0.0.0
# standalone server + the static assets it serves
COPY --from=build /app/.next/standalone ./
COPY --from=build /app/.next/static ./.next/static
COPY --from=build /app/public ./public
USER node
EXPOSE 3000
CMD ["node", "server.js"]
