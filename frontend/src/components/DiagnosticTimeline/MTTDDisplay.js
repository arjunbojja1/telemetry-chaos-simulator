import React from "react";

export default function MTTDDisplay({ mttd_ms }) {
  if (mttd_ms == null) {
    return <span className="text-xs text-gray-500 animate-pulse">⏱ Detecting...</span>;
  }
  return (
    <span className="text-xs text-green-400 font-bold">
      MTTD: {(mttd_ms / 1000).toFixed(2)}s
    </span>
  );
}
