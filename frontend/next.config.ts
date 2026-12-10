import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // "standalone" bundles only the files the server needs into .next/standalone,
  // so the Docker image for AWS stays small (no full node_modules).
  output: "standalone",
  cacheComponents: true,
  partialPrefetching: true,
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
