/**
 * Zustand store for the video editor state.
 * Manages clips, timeline tracks, playback, and selection.
 */
import { create } from "zustand";
import { immer } from "zustand/middleware/immer";

export interface ClipItem {
  id: string;
  projectId: string;
  filename: string;
  duration: number;
  status: "uploading" | "processing" | "ready" | "error";
  thumbnailPath?: string;
  width?: number;
  height?: number;
  fps?: number;
  transcript?: TranscriptSegment[];
}

export interface TranscriptSegment {
  id: string;
  start: number;
  end: number;
  text: string;
  speaker?: string;
  confidence?: number;
}

export interface TimelineClip {
  id: string;
  clipId: string;
  trackIndex: number;
  startTime: number;   // position on timeline (seconds)
  endTime: number;
  trimStart: number;   // trim in-point within the source clip
  trimEnd: number;
}

export interface EditorState {
  projectId: string | null;
  clips: ClipItem[];
  timelineClips: TimelineClip[];
  selectedClipId: string | null;
  selectedTimelineClipId: string | null;
  playheadPosition: number;
  isPlaying: boolean;
  zoom: number;

  // Actions
  setProjectId: (id: string) => void;
  addClip: (clip: ClipItem) => void;
  updateClip: (id: string, patch: Partial<ClipItem>) => void;
  removeClip: (id: string) => void;
  selectClip: (id: string | null) => void;

  addTimelineClip: (tc: TimelineClip) => void;
  updateTimelineClip: (id: string, patch: Partial<TimelineClip>) => void;
  removeTimelineClip: (id: string) => void;
  selectTimelineClip: (id: string | null) => void;

  setPlayheadPosition: (pos: number) => void;
  setIsPlaying: (v: boolean) => void;
  setZoom: (zoom: number) => void;
  reset: () => void;
}

const initialState = {
  projectId: null,
  clips: [],
  timelineClips: [],
  selectedClipId: null,
  selectedTimelineClipId: null,
  playheadPosition: 0,
  isPlaying: false,
  zoom: 100,
};

export const useEditorStore = create<EditorState>()(
  immer((set) => ({
    ...initialState,

    setProjectId: (id) => set((s) => { s.projectId = id; }),

    addClip: (clip) => set((s) => { s.clips.push(clip); }),
    updateClip: (id, patch) =>
      set((s) => {
        const clip = s.clips.find((c) => c.id === id);
        if (clip) Object.assign(clip, patch);
      }),
    removeClip: (id) =>
      set((s) => {
        s.clips = s.clips.filter((c) => c.id !== id);
        s.timelineClips = s.timelineClips.filter((tc) => tc.clipId !== id);
      }),
    selectClip: (id) => set((s) => { s.selectedClipId = id; }),

    addTimelineClip: (tc) => set((s) => { s.timelineClips.push(tc); }),
    updateTimelineClip: (id, patch) =>
      set((s) => {
        const tc = s.timelineClips.find((c) => c.id === id);
        if (tc) Object.assign(tc, patch);
      }),
    removeTimelineClip: (id) =>
      set((s) => { s.timelineClips = s.timelineClips.filter((c) => c.id !== id); }),
    selectTimelineClip: (id) => set((s) => { s.selectedTimelineClipId = id; }),

    setPlayheadPosition: (pos) => set((s) => { s.playheadPosition = pos; }),
    setIsPlaying: (v) => set((s) => { s.isPlaying = v; }),
    setZoom: (zoom) => set((s) => { s.zoom = zoom; }),
    reset: () => set(() => initialState),
  }))
);
