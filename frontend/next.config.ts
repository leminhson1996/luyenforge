import type { NextConfig } from "next";

const API = process.env.FORGE_API ?? "http://127.0.0.1:8000";

const nextConfig: NextConfig = {
  // translating a lesson can take a minute or more; the proxy's default limit is 30 s
  experimental: { proxyTimeout: 200_000 },
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
  // the browser only ever talks to Next; /api is proxied to the FastAPI backend
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${API}/api/:path*` }];
  },
};

export default nextConfig;
