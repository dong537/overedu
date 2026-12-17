import type { Metadata } from "next";
import "./globals.css";

const siteUrl = process.env.NEXT_PUBLIC_SITE_URL;
const indexable = process.env.SITE_INDEXABLE === "true" && Boolean(siteUrl);
const canonicalUrl = indexable && siteUrl ? new URL("/", siteUrl) : undefined;

export const metadata: Metadata = {
  metadataBase: canonicalUrl,
  title: "国际教育数据目录｜院校、排名、专业项目与合作办学",
  description:
    "按来源浏览国际院校与考点、大学排名、专业项目及中外合作办学信息。演示样本保留来源链接，并提供 JSON 与字段 Schema。",
  applicationName: "国际教育数据目录",
  alternates: canonicalUrl ? { canonical: canonicalUrl } : undefined,
  robots: indexable
    ? { index: true, follow: true }
    : { index: false, follow: true },
  openGraph: {
    type: "website",
    locale: "zh_CN",
    title: "国际教育数据目录",
    description: "浏览带来源链接的国际教育数据演示样本，并直接读取 JSON。",
  },
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="zh-CN">
      <body>{children}</body>
    </html>
  );
}
