/**
 * Shared constants across the Clipper monorepo.
 */

/** Video upload limits */
export const MAX_VIDEO_SIZE_BYTES = 5 * 1024 * 1024 * 1024; // 5 GB
export const ACCEPTED_VIDEO_MIME_TYPES = [
  "video/mp4",
  "video/quicktime",
  "video/webm",
  "video/x-msvideo",
  "video/x-matroska",
  "video/mpeg",
];

/** Celery queue names */
export const QUEUES = {
  DEFAULT: "default",
  VIDEO: "video",
  AI: "ai",
} as const;

/** WebSocket event types */
export const WS_EVENTS = {
  CONNECTED: "connected",
  PONG: "pong",
  CLIP_UPLOAD_PROGRESS: "clip.upload.progress",
  CLIP_PROCESSING_DONE: "clip.processing.done",
  CLIP_TRANSCRIPTION_DONE: "clip.transcription.done",
  TIMELINE_UPDATED: "timeline.updated",
  EXPORT_PROGRESS: "export.progress",
  EXPORT_DONE: "export.done",
  AI_THINKING: "ai.thinking",
  AI_EDIT_APPLIED: "ai.edit.applied",
  ERROR: "error",
} as const;

/** Export resolutions */
export const EXPORT_RESOLUTIONS = ["1280x720", "1920x1080", "3840x2160"] as const;

/** Default export settings */
export const DEFAULT_EXPORT_SETTINGS = {
  resolution: "1920x1080" as const,
  fps: 30,
  crf: 23,
};
