/**
 * useUpload — handles multipart video upload with progress tracking.
 */
"use client";

import { useCallback, useState } from "react";
import axios from "axios";

const BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type UploadStatus = "idle" | "uploading" | "done" | "error";

export interface UploadResult {
  clip_id: string;
  task_id: string;
  status: string;
  filename: string;
  size_bytes: number;
}

export function useUpload(projectId: string) {
  const [progress, setProgress] = useState(0);
  const [status, setStatus] = useState<UploadStatus>("idle");
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<UploadResult | null>(null);

  const upload = useCallback(
    async (file: File): Promise<UploadResult | null> => {
      setStatus("uploading");
      setProgress(0);
      setError(null);
      setResult(null);

      const formData = new FormData();
      formData.append("file", file);

      const token =
        typeof window !== "undefined" ? localStorage.getItem("access_token") : null;

      try {
        const { data } = await axios.post<UploadResult>(
          `${BASE_URL}/api/v1/upload/video/${projectId}`,
          formData,
          {
            headers: {
              "Content-Type": "multipart/form-data",
              ...(token ? { Authorization: `Bearer ${token}` } : {}),
            },
            onUploadProgress: (evt) => {
              if (evt.total) {
                setProgress(Math.round((evt.loaded / evt.total) * 100));
              }
            },
          }
        );
        setResult(data);
        setStatus("done");
        setProgress(100);
        return data;
      } catch (err: unknown) {
        const msg =
          axios.isAxiosError(err)
            ? (err.response?.data?.detail ?? err.message)
            : "Upload failed";
        setError(msg);
        setStatus("error");
        return null;
      }
    },
    [projectId]
  );

  const reset = useCallback(() => {
    setProgress(0);
    setStatus("idle");
    setError(null);
    setResult(null);
  }, []);

  return { upload, progress, status, error, result, reset };
}
