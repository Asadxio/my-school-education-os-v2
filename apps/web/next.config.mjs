/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  output: 'export',
  trailingSlash: true,
  transpilePackages: ['@myschool/shared'],
  images: {
    unoptimized: true,
  },
};

export default nextConfig;
