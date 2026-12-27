const pages = process.env.NEXT_PUBLIC_PAGES_DEMO === "true";
export default {
  devIndicators: false,
  ...(pages
    ? {
        output: "export",
        basePath: process.env.PAGES_BASE_PATH || "",
        trailingSlash: true,
        images: { unoptimized: true },
      }
    : {
        experimental: { proxyTimeout: 300000 },
        async rewrites() {
          return [
            {
              source: "/api/:path*",
              destination:
                (process.env.API_URL || "http://127.0.0.1:8100") + "/:path*",
            },
          ];
        },
      }),
};
