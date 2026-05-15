import React, { useRef, useEffect, useState, useCallback } from "react";
import { useEditorStore, TimelineClip } from "@/store/editor.store";

/**
 * 1. Playback Synchronization Logic
 * Syncs the playhead with the actual HTML video element.
 */
export const usePlaybackSync = (videoRef: React.RefObject<HTMLVideoElement>) => {
  const { isPlaying, playheadPosition, setPlayheadPosition, setIsPlaying } = useEditorStore();
  const requestRef = useRef<number>();

  const syncPlayhead = useCallback(() => {
    if (videoRef.current && isPlaying) {
      setPlayheadPosition(videoRef.current.currentTime);
      requestRef.current = requestAnimationFrame(syncPlayhead);
    }
  }, [isPlaying, setPlayheadPosition, videoRef]);

  useEffect(() => {
    if (isPlaying) {
      videoRef.current?.play().catch(() => setIsPlaying(false));
      requestRef.current = requestAnimationFrame(syncPlayhead);
    } else {
      videoRef.current?.pause();
      if (requestRef.current) cancelAnimationFrame(requestRef.current);
    }
    return () => {
      if (requestRef.current) cancelAnimationFrame(requestRef.current);
    };
  }, [isPlaying, syncPlayhead, videoRef, setIsPlaying]);

  // Handle manual seeks from the timeline UI
  useEffect(() => {
    if (!isPlaying && videoRef.current) {
      if (Math.abs(videoRef.current.currentTime - playheadPosition) > 0.1) {
        videoRef.current.currentTime = playheadPosition;
      }
    }
  }, [playheadPosition, isPlaying, videoRef]);
};

/**
 * 2. Draggable Timeline Clip Component
 */
interface TimelineClipProps {
  clip: TimelineClip;
  pixelsPerSecond: number;
}

const TimelineClipNode: React.FC<TimelineClipProps> = ({ clip, pixelsPerSecond }) => {
  const { updateTimelineClip, selectTimelineClip, selectedTimelineClipId } = useEditorStore();
  const [isDragging, setIsDragging] = useState(false);
  const [startX, setStartX] = useState(0);

  const left = clip.startTime * pixelsPerSecond;
  const width = (clip.endTime - clip.startTime) * pixelsPerSecond;
  const isSelected = selectedTimelineClipId === clip.id;

  const handlePointerDown = (e: React.PointerEvent) => {
    e.stopPropagation();
    setIsDragging(true);
    setStartX(e.clientX - left);
    selectTimelineClip(clip.id);
  };

  const handlePointerMove = (e: PointerEvent) => {
    if (!isDragging) return;
    const newLeft = Math.max(0, e.clientX - startX);
    const newStartTime = newLeft / pixelsPerSecond;
    const duration = clip.endTime - clip.startTime;
    
    // Frame-accurate snapping logic could be added here
    updateTimelineClip(clip.id, {
      startTime: newStartTime,
      endTime: newStartTime + duration,
    });
  };

  const handlePointerUp = () => {
    setIsDragging(false);
  };

  useEffect(() => {
    if (isDragging) {
      window.addEventListener("pointermove", handlePointerMove);
      window.addEventListener("pointerup", handlePointerUp);
      return () => {
        window.removeEventListener("pointermove", handlePointerMove);
        window.removeEventListener("pointerup", handlePointerUp);
      };
    }
  }, [isDragging, handlePointerMove]);

  return (
    <div
      onPointerDown={handlePointerDown}
      className={`absolute top-1 bottom-1 rounded-md overflow-hidden cursor-grab active:cursor-grabbing border-2 ${
        isSelected ? "border-blue-500 shadow-lg z-10" : "border-slate-700 opacity-90 hover:opacity-100"
      }`}
      style={{ left: `${left}px`, width: `${width}px`, backgroundColor: "rgba(59, 130, 246, 0.5)" }}
    >
      <div className="text-xs text-white p-1 truncate font-medium">Clip {clip.id.substring(0, 4)}</div>
    </div>
  );
};

/**
 * 3. Track Layer Architecture
 */
interface TrackProps {
  index: number;
  clips: TimelineClip[];
  pixelsPerSecond: number;
}

const Track: React.FC<TrackProps> = ({ index, clips, pixelsPerSecond }) => {
  return (
    <div className="h-16 border-b border-slate-800 relative bg-slate-900/50 flex items-center">
      <div className="w-24 shrink-0 border-r border-slate-800 bg-slate-900 h-full flex items-center px-2 text-xs font-semibold text-slate-400 z-10">
        Track {index}
      </div>
      <div className="flex-1 relative h-full">
        {clips.map((clip) => (
          <TimelineClipNode key={clip.id} clip={clip} pixelsPerSecond={pixelsPerSecond} />
        ))}
      </div>
    </div>
  );
};

/**
 * 4. Main Timeline Engine Component
 */
export const TimelineEngine: React.FC = () => {
  const { timelineClips, playheadPosition, zoom, setPlayheadPosition } = useEditorStore();
  const timelineRef = useRef<HTMLDivElement>(null);

  // Calculate scaling
  const pixelsPerSecond = 50 * (zoom / 100);

  // Group clips by track
  const tracks: Record<number, TimelineClip[]> = {};
  timelineClips.forEach((c) => {
    if (!tracks[c.trackIndex]) tracks[c.trackIndex] = [];
    tracks[c.trackIndex].push(c);
  });
  const maxTrack = Math.max(0, ...Object.keys(tracks).map(Number));

  // Handle timeline seeking
  const handleTimelineClick = (e: React.MouseEvent) => {
    if (!timelineRef.current) return;
    const rect = timelineRef.current.getBoundingClientRect();
    const clickX = e.clientX - rect.left + timelineRef.current.scrollLeft - 96; // 96 is the track header width
    if (clickX > 0) {
      setPlayheadPosition(clickX / pixelsPerSecond);
    }
  };

  return (
    <div className="flex flex-col h-full bg-slate-950 text-slate-200 select-none overflow-hidden">
      {/* Time Ruler */}
      <div className="h-6 border-b border-slate-800 bg-slate-900 flex sticky top-0 z-20 overflow-hidden" ref={timelineRef} onClick={handleTimelineClick}>
        <div className="w-24 shrink-0 border-r border-slate-800 bg-slate-900" />
        <div className="flex-1 relative">
           {/* Playhead Indicator */}
          <div 
            className="absolute top-0 bottom-0 w-0.5 bg-red-500 z-30 pointer-events-none"
            style={{ left: `${playheadPosition * pixelsPerSecond}px` }}
          >
            <div className="w-3 h-3 bg-red-500 rotate-45 -translate-x-1/2 -translate-y-1/2" />
          </div>
        </div>
      </div>

      {/* Tracks */}
      <div className="flex-1 overflow-auto relative custom-scrollbar">
        {Array.from({ length: maxTrack + 2 }).map((_, i) => (
          <Track key={i} index={i} clips={tracks[i] || []} pixelsPerSecond={pixelsPerSecond} />
        ))}
      </div>
    </div>
  );
};
