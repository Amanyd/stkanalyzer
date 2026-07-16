import type { NextConfig } from "next";
import path from "path";

const nextConfig: NextConfig = {
  experimental: {
    // Force the frontend root so it doesn't pick up lockfiles in parent directories
    turbo: {
      root: path.join(__dirname),
    }
  }
};

export default nextConfig;
