"use client";

import { useState } from "react";

type CopyJsonButtonProps = {
  json: string;
  fileName: string;
};

export function CopyJsonButton({ json, fileName }: CopyJsonButtonProps) {
  const [status, setStatus] = useState("");

  async function copyJson() {
    try {
      await navigator.clipboard.writeText(json);
      setStatus("JSON 已复制到剪贴板。");
    } catch {
      setStatus("复制失败，可选择下方 JSON 代码块手动复制。");
    }
  }

  function downloadJson() {
    const file = new Blob([json], { type: "application/json;charset=utf-8" });
    const objectUrl = URL.createObjectURL(file);
    const link = document.createElement("a");
    link.href = objectUrl;
    link.download = fileName;
    link.click();
    URL.revokeObjectURL(objectUrl);
    setStatus("JSON 文件已下载。");
  }

  return (
    <div className="json-actions">
      <button className="button button-secondary" type="button" onClick={copyJson}>
        复制 JSON
      </button>
      <button className="button button-dark" type="button" onClick={downloadJson}>
        下载 JSON
      </button>
      <p className="action-status" role="status" aria-live="polite">
        {status}
      </p>
    </div>
  );
}
