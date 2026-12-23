import type { NextConfig } from "next";

const ONE_YEAR_IN_SECONDS = 31536000;

const KEPT_FOR_A_YEAR = [
  { key: "Cache-Control", value: `public, max-age=${ONE_YEAR_IN_SECONDS}, immutable` },
];

const nextConfig: NextConfig = {
  reactStrictMode: true,
  trailingSlash: true,
  async headers() {
    return ["fonts", "sky", "clips", "logos"].map((folder) => ({ source: `/${folder}/:path*`, headers: KEPT_FOR_A_YEAR }));
  },
};

export default nextConfig;
