/**
 * UploadZone — drag-and-drop + click-to-select video uploader.
 */
"use client";

import { useCallback, useState } from "react";
import { useDropzone } from "react-dropzone";
import { cn } from "@/lib/utils";
import { useUpload } from "@/hooks/useUpload";
import { formatBytes } from "@/lib/utils";

const ACCEPTED_VIDEO = {
  "video/mp4": [".mp4"],
  "video/quicktime": [".mov"],
  "video/webm": [".webm"],
  "video/x-msvideo": [".avi"],
  "video/x-matroska": [".mkv"],
};

interface UploadZoneProps {
  projectId: string;
  onSuccess?: (clipId: string) => void;
  className?: string;
}

export function UploadZone({ projectId, onSuccess, className }: UploadZoneProps) {
  const { upload, progress, status, error, reset } = useUpload(projectId);
  const [file, setFile] = useState<File | null>(null);

  const onDrop = useCallback(
    async (accepted: File[]) => {
      const f = accepted[0];
      if (!f) return;
      setFile(f);
      const result = await upload(f);
      if (result) onSuccess?.(result.clip_id);
    },
    [upload, onSuccess]
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: ACCEPTED_VIDEO,
    maxFiles: 1,
    disabled: status === "uploading",
  });

  if (status === "done" && file) {
    return (
      <div className={cn("glass-card p-6 flex flex-col items-center gap-3", className)}>
        <div className="flex h-10 w-10 items-center justify-center rounded-full bg-emerald-500/20">
          <svg className="h-5 w-5 text-emerald-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
          </svg>
        </div>
        <p className="text-sm font-medium text-white">{file.name}</p>
        <p className="text-xs text-white/40">Upload complete · Processing…</p>
        <button onClick={reset} className="btn-ghost text-xs py-1.5 px-3">Upload another</button>
      </div>
    );
  }

  return (
    <div
      {...getRootProps()}
      className={cn(
        "glass-card p-8 flex flex-col items-center gap-4 cursor-pointer transition-all duration-200",
        isDragActive && "border-brand-500/60 bg-brand-500/5 shadow-glow-sm",
        status === "uploading" && "pointer-events-none",
        className
      )}
    >
      <input {...getInputProps()} />

      {status === "uploading" ? (
        <>
          <div className="text-sm text-white/60">{file?.name}</div>
          <div className="w-full bg-white/10 rounded-full h-1.5 overflow-hidden">
            <div
              className="h-full bg-gradient-to-r from-brand-500 to-accent-purple rounded-full transition-all duration-300"
              style={{ width: `${progress}%` }}
            />
          </div>
          <span className="text-xs text-white/40">{progress}% — {formatBytes(file?.size ?? 0)}</span>
        </>
      ) : (
        <>
          <div className={cn(
            "flex h-12 w-12 items-center justify-center rounded-2xl border-2 border-dashed transition-colors duration-200",
            isDragActive ? "border-brand-400 text-brand-400" : "border-white/20 text-white/30"
          )}>
            <svg className="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5}
                d="M3 16.5v2.25A2.25 2.25 0 005.25 21h13.5A2.25 2.25 0 0021 18.75V16.5m-13.5-9L12 3m0 0l4.5 4.5M12 3v13.5" />
            </svg>
          </div>
          <div className="text-center">
            <p className="text-sm font-medium text-white/70">
              {isDragActive ? "Drop your video here" : "Drag & drop a video"}
            </p>
            <p className="text-xs text-white/35 mt-1">
              or <span className="text-brand-400">click to browse</span> · MP4, MOV, WebM, MKV · Max 5 GB
            </p>
          </div>
        </>
      )}

      {error && (
        <p className="text-xs text-red-400 bg-red-500/10 border border-red-500/20 rounded-lg px-3 py-2 w-full text-center">
          {error}
        </p>
      )}
    </div>
  );
}
