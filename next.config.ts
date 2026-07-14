import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  async redirects() {
    return [
      {
        source: "/bioreactor",
        destination: "/bioreactor/index.html",
        permanent: false,
      },
      {
        source: "/bioreactor/",
        destination: "/bioreactor/index.html",
        permanent: false,
      },
    ];
  },
};

export default nextConfig;
