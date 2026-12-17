import type { NextConfig } from "next";

const apiBaseUrl = process.env.TRACKFLOW_API_URL ?? "http://127.0.0.1:8000";

const nextConfig: NextConfig = {
	devIndicators: false,
	async rewrites() {
		return [
			{
				source: "/auth/:path*",
				destination: `${apiBaseUrl}/auth/:path*`,
			},
			{
				source: "/profiles/:path*",
				destination: `${apiBaseUrl}/profiles/:path*`,
			},
			{
				source: "/users/:path*",
				destination: `${apiBaseUrl}/users/:path*`,
			},
			{
				source: "/api/incidents/:path*",
				destination: `${apiBaseUrl}/api/incidents/:path*`,
			},
		];
	},
};

export default nextConfig;
