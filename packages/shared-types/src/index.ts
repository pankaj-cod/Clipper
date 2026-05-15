/**
 * @clipper/shared-types — re-exports all cross-app type definitions.
 * Import from here in both frontend and any future packages.
 */
export type {
  // Auth
  TokenResponse,

  // Projects
  Project,
  ProjectStatus,

  // Clips
  Clip,
  ClipStatus,

  // Transcript
  TranscriptSegment,
  WordTimestamp,
  TranscriptData,

  // Timeline
  TimelineTrackClip,
  TimelineData,
  Timeline,

  // Export
  ExportJob,
  ExportStatus,
  ExportSettings,

  // AI
  SearchResult,
  AIOperation,
  AIEditResult,

  // WebSocket
  WSEventType,
  WSEvent,

  // Errors
  APIError,
} from "../../apps/frontend/src/types/api";
