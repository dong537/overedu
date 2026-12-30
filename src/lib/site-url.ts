export function siteUrlFor(path = ""): string | undefined {
  const configured = (process.env.NEXT_PUBLIC_CANONICAL_URL || process.env.NEXT_PUBLIC_SITE_URL)
    ?.trim()
    .replace(/\/+$/, "");
  if (!configured) return undefined;
  const suffix = path.replace(/^\/+/, "");
  return suffix ? `${configured}/${suffix}` : `${configured}/`;
}
