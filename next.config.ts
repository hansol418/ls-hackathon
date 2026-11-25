import type { NextConfig } from "next";

// 개발 중에는 Python 엔진(uvicorn, 8000번)으로, 배포에서는 Vercel Python 함수(api/index.py)로 보낸다.
const engineDestination =
  process.env.NODE_ENV === "development"
    ? "http://127.0.0.1:8000/api/py/:path*"
    : "/api/";

const nextConfig: NextConfig = {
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
  async rewrites() {
    return [
      { source: "/api/py/:path*", destination: engineDestination },
      // 발표 슬라이드(scripts/build_slides.py가 만든 한 파일)를 /slides 주소로 연다.
      { source: "/slides", destination: "/slides/index.html" },
    ];
  },
};

export default nextConfig;
