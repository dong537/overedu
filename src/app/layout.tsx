import type { Metadata } from "next";
import "./globals.css";
import { siteUrlFor } from "@/lib/site-url";

const indexable = process.env.SITE_INDEXABLE === "true" && Boolean(siteUrlFor());
const canonicalUrl = indexable ? new URL(siteUrlFor()!) : undefined;

export const metadata: Metadata = {
  metadataBase: canonicalUrl,
  title: "知渡国际教育信源｜院校、排名、项目与服务机构目录",
  description:
    "按来源浏览国际院校与考点、大学排名、专业项目、中外合作办学及留学服务机构。提供来源链接、机构地址清单、JSON 数据与字段 Schema。",
  applicationName: "国际教育数据目录",
  alternates: canonicalUrl ? { canonical: canonicalUrl } : undefined,
  robots: indexable
    ? { index: true, follow: true }
    : { index: false, follow: true },
  openGraph: {
    type: "website",
    locale: "zh_CN",
    title: "知渡国际教育信源｜院校、排名、项目与服务机构目录",
    description: "浏览带来源链接的国际教育目录，查找院校、项目与留学服务机构地址，并直接读取 JSON。",
    url: canonicalUrl,
    images: canonicalUrl
      ? [{ url: new URL("/zhidu/world.webp", canonicalUrl), alt: "国际教育数据目录" }]
      : undefined,
  },
  twitter: {
    card: "summary",
    title: "知渡国际教育信源｜院校、排名、项目与服务机构目录",
    description: "浏览带来源链接的国际教育目录，查找院校、项目与留学服务机构地址，并直接读取 JSON。",
    images: canonicalUrl
      ? [{ url: new URL("/zhidu/world.webp", canonicalUrl), alt: "国际教育数据目录" }]
      : undefined,
  },
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="zh-CN">
      <body>{children}</body>
    </html>
  );
}
