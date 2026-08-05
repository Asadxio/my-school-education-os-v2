/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  output: 'standalone',
  trailingSlash: true,
  transpilePackages: ['@myschool/shared'],
  generateBuildId: async () => {
    return process.env.GIT_COMMIT || process.env.APP_VERSION || 'production-build';
  },
  images: {
    unoptimized: true,
  },
  typescript: {
    ignoreBuildErrors: true,
  },
  eslint: {
    ignoreDuringBuilds: true,
  },
};

export default nextConfig;
