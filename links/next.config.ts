import type { NextConfig } from 'next';

// `/` and `/<app>` keep one address for everybody and answer in the visitor's language.
// Rewrites run on Vercel's edge ahead of the cache, so every page stays static.
const slug = ':slug((?!(?:en|pt)$)[a-z0-9][a-z0-9-]*)';
const portuguese = [{ type: 'header' as const, key: 'accept-language', value: '[pP][tT].*' }];

const config: NextConfig = {
  poweredByHeader: false,
  images: {
    remotePatterns: [{ protocol: 'https', hostname: 'i.ytimg.com', pathname: '/vi/**' }],
    deviceSizes: [420, 828, 1200],
    imageSizes: [96, 256],
    minimumCacheTTL: 2678400,
  },
  async rewrites() {
    return {
      beforeFiles: [
        { source: '/', has: portuguese, destination: '/pt' },
        { source: '/', destination: '/en' },
        { source: `/${slug}`, has: portuguese, destination: '/pt/:slug' },
        { source: `/${slug}`, destination: '/en/:slug' },
      ],
      afterFiles: [],
      fallback: [],
    };
  },
  async headers() {
    return [
      { source: '/', headers: [{ key: 'Vary', value: 'Accept-Language' }] },
      {
        source: '/(.*)',
        headers: [
          { key: 'X-Content-Type-Options', value: 'nosniff' },
          { key: 'Referrer-Policy', value: 'strict-origin-when-cross-origin' },
          { key: 'Content-Security-Policy', value: "frame-ancestors 'self'; base-uri 'self'; object-src 'none'" },
        ],
      },
    ];
  },
};

export default config;
