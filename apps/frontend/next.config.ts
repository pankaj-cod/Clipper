import type { NextConfig } from "next";

// NEXT_PUBLIC_ vars are injected at build/start time, but next.config.ts is
// evaluated before that injection in some environments. Use a plain env var
// (without NEXT_PUBLIC_) for server-side config like rewrites, with a fallback.
const API_URL = process.env.INTERNAL_API_URL ?? process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

const nextConfig: NextConfig = {
  // standalone output is only needed for production Docker deployments
  ...(process.env.NODE_ENV === "production" ? { output: "standalone" } : {}),
  reactStrictMode: true,

  images: {
    remotePatterns: [
      { protocol: "http", hostname: "localhost" },
      { protocol: "https", hostname: "*.amazonaws.com" },
    ],
  },

  async rewrites() {
    return [
      {
        source: "/api/backend/:path*",
        destination: `${API_URL}/api/v1/:path*`,
      },
    ];
  },

  async headers() {
    return [
      {
        source: "/(.*)",
        headers: [
          { key: "X-Frame-Options", value: "DENY" },
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
        ],
      },
    ];
  },
};

export default nextConfig;
