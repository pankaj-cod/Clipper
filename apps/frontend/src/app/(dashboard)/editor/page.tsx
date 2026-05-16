"use client";

import { useState, useEffect, useCallback, useRef, Suspense } from "react";
import { useSearchParams } from "next/navigation";
import { UploadZone } from "@/components/upload/UploadZone";
import { ClipCard } from "@/components/editor/ClipCard";
import { TimelineEngine, usePlaybackSync } from "@/components/editor/TimelineEngine";
import { useEditorStore } from "@/store/editor.store";
import apiClient from "@/lib/api";
import type { Clip } from "@/types/api";
import { nanoid } from "nanoid";

function Editor() {
  const searchParams = useSearchParams();
  const projectId = searchParams.get("project");
  const setProjectId = useEditorStore((s) => s.setProjectId);
  const clips = useEditorStore((s) => s.clips);
  const addClip = useEditorStore((s) => s.addClip);
  const selectedClipId = useEditorStore((s) => s.selectedClipId);
  const selectClip = useEditorStore((s) => s.selectClip);
  const timelineClips = useEditorStore((s) => s.timelineClips);
  const addTimelineClip = useEditorStore((s) => s.addTimelineClip);
  const isPlaying = useEditorStore((s) => s.isPlaying);
  const setIsPlaying = useEditorStore((s) => s.setIsPlaying);
  const [showUpload, setShowUpload] = useState(false);
  const [mediaClips, setMediaClips] = useState<Clip[]>([]);
  const [loadingClips, setLoadingClips] = useState(false);

  const videoRef = useRef<HTMLVideoElement>(null);
  usePlaybackSync(videoRef);

  useEffect(() => {
    if (projectId) {
      setProjectId(projectId);
    }
  }, [projectId, setProjectId]);

  // Fetch clips from backend for this project
  const fetchClips = useCallback(async () => {
    if (!projectId) return;
    setLoadingClips(true);
    try {
      const { data } = await apiClient.get<Clip[]>(`/clips/${projectId}`);
      // Backend returns original_filename as 'filename'; normalize for ClipCard
      const normalized = data.map((c) => ({
        ...c,
        original_filename: c.original_filename ?? c.filename,
      }));
      setMediaClips(normalized);

      // Sync clips into the editor store (avoid duplicates)
      data.forEach((clip) => {
        const exists = useEditorStore.getState().clips.find((c) => c.id === clip.id);
        if (!exists) {
          addClip({
            id: clip.id,
            projectId: projectId,
            filename: clip.original_filename ?? clip.filename,
            duration: clip.duration ?? 0,
            status: clip.status,
            thumbnailPath: clip.thumbnail_path ?? undefined,
            width: clip.width ?? undefined,
            height: clip.height ?? undefined,
            fps: clip.fps ?? undefined,
          });
        }
      });
    } catch (err) {
      console.error("Failed to fetch clips:", err);
    } finally {
      setLoadingClips(false);
    }
  }, [projectId, addClip]);

  // Load clips on mount and when projectId changes
  useEffect(() => {
    fetchClips();
  }, [fetchClips]);

  // After upload success: refetch clips
  const handleUploadSuccess = useCallback(
    (clipId: string) => {
      setShowUpload(false);
      // Give backend a moment to commit the record, then refetch
      setTimeout(() => fetchClips(), 500);
    },
    [fetchClips]
  );

  // Add clip to timeline when user clicks on a media clip
  const handleAddToTimeline = useCallback(
    (clip: Clip) => {
      selectClip(clip.id);

      // Check if this clip is already on the timeline
      const alreadyOnTimeline = timelineClips.some((tc) => tc.clipId === clip.id);
      if (alreadyOnTimeline) return;

      // Calculate start position: place after the last clip on track 0
      const track0Clips = timelineClips.filter((tc) => tc.trackIndex === 0);
      const lastEnd = track0Clips.length > 0
        ? Math.max(...track0Clips.map((tc) => tc.endTime))
        : 0;

      const duration = clip.duration ?? 10; // default 10s if unknown
      addTimelineClip({
        id: nanoid(),
        clipId: clip.id,
        trackIndex: 0,
        startTime: lastEnd,
        endTime: lastEnd + duration,
        trimStart: 0,
        trimEnd: duration,
      });
    },
    [selectClip, timelineClips, addTimelineClip]
  );

  return (
    <div className="flex flex-col h-full">
      {/* Top toolbar */}
      <header className="flex items-center justify-between px-4 py-2.5 border-b border-white/[0.06] bg-surface-1 flex-shrink-0">
        <div className="flex items-center gap-3">
          <span className="text-sm font-semibold text-white/80">Untitled Project</span>
          <span className="badge badge-amber">Draft</span>
        </div>
        <div className="flex items-center gap-2">
          <button className="btn-ghost text-xs py-1.5 px-3">Save</button>
          <button className="btn-primary text-xs py-1.5 px-4">Export</button>
        </div>
      </header>

      {/* Editor body */}
      <div className="flex flex-1 overflow-hidden">
        {/* Media panel */}
        <aside className="w-64 border-r border-white/[0.06] flex flex-col flex-shrink-0">
          <div className="panel-header">
            <span>Media</span>
            <button
              className="btn-icon w-7 h-7 text-xs"
              onClick={() => setShowUpload(true)}
            >
              +
            </button>
          </div>
          <div className="flex-1 overflow-y-auto p-2 space-y-2">
            {loadingClips && (
              <div className="flex items-center justify-center py-8">
                <div className="h-5 w-5 animate-spin rounded-full border-2 border-white/20 border-t-brand-400" />
              </div>
            )}

            {!loadingClips && mediaClips.length === 0 && (
              <div className="flex items-center justify-center text-white/25 text-sm p-4 text-center h-full">
                Drop videos here or click + to upload
              </div>
            )}

            {mediaClips.map((clip) => (
              <div key={clip.id} className="relative group">
                <ClipCard
                  clip={clip}
                  isSelected={selectedClipId === clip.id}
                  onSelect={() => handleAddToTimeline(clip)}
                />
                {/* "Add to timeline" hint on hover if not already added */}
                {!timelineClips.some((tc) => tc.clipId === clip.id) && clip.status === "ready" && (
                  <div className="absolute inset-0 flex items-center justify-center bg-black/40 opacity-0 group-hover:opacity-100 transition-opacity rounded-xl pointer-events-none">
                    <span className="text-[10px] text-white/80 bg-black/60 px-2 py-1 rounded-md">
                      Click to add to timeline
                    </span>
                  </div>
                )}
                {timelineClips.some((tc) => tc.clipId === clip.id) && (
                  <div className="absolute top-1.5 right-1.5">
                    <span className="text-[10px] bg-emerald-500/20 text-emerald-400 px-1.5 py-0.5 rounded-full">
                      On timeline
                    </span>
                  </div>
                )}
              </div>
            ))}
          </div>
        </aside>

        {/* Preview + Timeline */}
        <div className="flex-1 flex flex-col overflow-hidden">
          {/* Video preview */}
          <div className="flex-1 flex items-center justify-center bg-black min-h-0 relative">
            {selectedClipId ? (
              <video
                ref={videoRef}
                src={`/api/backend/clips/stream/${selectedClipId}`}
                className="w-full h-full object-contain"
                playsInline
                preload="auto"
              />
            ) : (
              <div className="text-white/20 text-sm">No clip selected</div>
            )}
          </div>

          {/* Playback controls */}
          <div className="flex items-center justify-center gap-4 py-3 border-t border-b border-white/[0.06] bg-surface-1">
            <button className="btn-icon">⏮</button>
            <button
              className="btn-icon w-10 h-10 bg-brand-500/20 hover:bg-brand-500/40 text-brand-300"
              onClick={() => setIsPlaying(!isPlaying)}
            >
              {isPlaying ? "⏸" : "▶"}
            </button>
            <button className="btn-icon">⏭</button>
            <span className="text-xs text-white/40 font-mono ml-4">
              {/* Could add time display here */}
              00:00:00 / 00:00:00
            </span>
          </div>

          {/* Timeline */}
          <div className="h-48 flex flex-col border-t border-white/[0.06] bg-surface-1 flex-shrink-0">
            {timelineClips.length > 0 ? (
              <TimelineEngine />
            ) : (
              <>
                <div className="panel-header py-2 px-3">
                  <span className="text-xs">Timeline</span>
                </div>
                <div className="flex-1 px-3 py-2 overflow-x-auto no-scrollbar">
                  <div className="timeline-track min-w-full">
                    <div className="flex items-center justify-center h-full text-white/20 text-xs">
                      Add clips from the media panel
                    </div>
                  </div>
                </div>
              </>
            )}
          </div>
        </div>

        {/* AI panel */}
        <aside className="w-72 border-l border-white/[0.06] flex flex-col flex-shrink-0">
          <div className="panel-header">
            <span>AI Assistant</span>
            <span className="badge badge-purple text-[10px]">Beta</span>
          </div>
          <div className="flex-1 overflow-y-auto p-4 space-y-3 text-sm text-white/40">
            <p>Ask me to edit your video in plain English:</p>
            <ul className="space-y-1.5 list-none">
              {[
                '"Remove all silences"',
                '"Add subtitles"',
                '"Cut to the highlights"',
                '"Speed up by 1.5x"',
              ].map((e) => (
                <li key={e}>
                  <button className="w-full text-left px-3 py-2 rounded-lg bg-white/[0.04] hover:bg-white/[0.07] border border-white/[0.06] hover:border-white/10 transition-colors text-white/60 text-xs">
                    {e}
                  </button>
                </li>
              ))}
            </ul>
          </div>
          <div className="p-3 border-t border-white/[0.06]">
            <div className="flex gap-2">
              <input
                type="text"
                placeholder="Describe an edit…"
                className="input-base text-xs py-2"
              />
              <button className="btn-primary px-3 py-2 text-xs flex-shrink-0">→</button>
            </div>
          </div>
        </aside>
      </div>

      {/* Upload modal */}
      {showUpload && projectId && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm">
          <div className="glass-card p-6 w-full max-w-md mx-4 animate-slide-up">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold text-white">Add Media</h2>
              <button
                className="btn-icon w-7 h-7 text-xs text-white/40 hover:text-white"
                onClick={() => setShowUpload(false)}
              >
                ✕
              </button>
            </div>
            <UploadZone
              projectId={projectId}
              onSuccess={handleUploadSuccess}
            />
          </div>
        </div>
      )}
    </div>
  );
}

export default function EditorPage() {
  return (
    <Suspense fallback={<div className="h-full flex items-center justify-center">Loading editor...</div>}>
      <Editor />
    </Suspense>
  );
}
