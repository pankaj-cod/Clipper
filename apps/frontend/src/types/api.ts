/**
 * Shared TypeScript type definitions matching backend Pydantic schemas.
 */

// ── Auth ─────────────────────────────────────────────────────
export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  user_id: string;
}

// ── Project ──────────────────────────────────────────────────
export type ProjectStatus = "draft" | "processing" | "ready" | "archived";

export interface Project {
  id: string;
  owner_id: string;
  title: string;
  description: string | null;
  status: ProjectStatus;
  meta: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

// ── Clip ─────────────────────────────────────────────────────
export type ClipStatus = "uploading" | "processing" | "ready" | "error";

export interface Clip {
  id: string;
  project_id: string;
  filename: string;
  original_filename: string;
  storage_path: string;
  file_size: number | null;
  duration: number | null;
  width: number | null;
  height: number | null;
  fps: number | null;
  codec: string | null;
  status: ClipStatus;
  thumbnail_path: string | null;
  transcript: TranscriptData | null;
  meta: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

// ── Transcript ────────────────────────────────────────────────
export interface TranscriptSegment {
  start: number;
  end: number;
  text: string;
  speaker?: string;
  confidence?: number;
  words?: WordTimestamp[];
}

export interface WordTimestamp {
  word: string;
  start: number;
  end: number;
  score: number;
}

export interface TranscriptData {
  language: string;
  segments: TranscriptSegment[];
}

// ── Timeline ─────────────────────────────────────────────────
export interface TimelineTrackClip {
  id: string;
  clip_id: string;
  track_index: number;
  start_time: number;
  end_time: number;
  trim_start: number;
  trim_end: number;
}

export interface TimelineData {
  clips: TimelineTrackClip[];
  duration: number;
  tracks: number;
}

export interface Timeline {
  project_id: string;
  data: TimelineData;
  version: number;
}

// ── Export ────────────────────────────────────────────────────
export type ExportStatus = "pending" | "running" | "done" | "failed";

export interface ExportJob {
  export_job_id: string;
  status: ExportStatus;
  progress: number;
  output_path: string | null;
  error: string | null;
}

export interface ExportSettings {
  resolution: "1920x1080" | "1280x720" | "3840x2160";
  fps: 24 | 30 | 60;
  crf: number;
}

// ── AI ────────────────────────────────────────────────────────
export interface SearchResult {
  id: string;
  clip_id: string;
  start_time: number;
  end_time: number;
  text: string;
  speaker: string | null;
  score: number;
}

export interface AIOperation {
  type:
    | "trim_clip"
    | "cut"
    | "merge"
    | "add_caption"
    | "remove_clip"
    | "reorder"
    | "adjust_speed";
  [key: string]: unknown;
}

export interface AIEditResult {
  reasoning: string;
  operations: AIOperation[];
}

// ── WebSocket Events ──────────────────────────────────────────
export type WSEventType =
  | "connected"
  | "pong"
  | "clip.upload.progress"
  | "clip.processing.done"
  | "clip.transcription.done"
  | "timeline.updated"
  | "export.progress"
  | "export.done"
  | "ai.thinking"
  | "ai.edit.applied"
  | "error";

export interface WSEvent<T = Record<string, unknown>> {
  type: WSEventType;
  payload: T;
}

// ── API Error ─────────────────────────────────────────────────
export interface APIError {
  detail: string | { msg: string; type: string }[];
}
