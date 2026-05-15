/**
 * ClipCard — media panel clip thumbnail card.
 */
"use client";

import { cn } from "@/lib/utils";
import { formatTimecode } from "@/lib/utils";
import type { Clip } from "@/types/api";

interface ClipCardProps {
  clip: Clip;
  isSelected?: boolean;
  onSelect?: (clip: Clip) => void;
  onDragStart?: (clip: Clip) => void;
}

const statusColors: Record<string, string> = {
  uploading:  "badge-amber",
  processing: "badge-blue",
  ready:      "badge-green",
  error:      "badge-red",
};

export function ClipCard({ clip, isSelected, onSelect, onDragStart }: ClipCardProps) {
  return (
    <div
      role="button"
      tabIndex={0}
      draggable={clip.status === "ready"}
      onClick={() => onSelect?.(clip)}
      onDragStart={() => onDragStart?.(clip)}
      onKeyDown={(e) => e.key === "Enter" && onSelect?.(clip)}
      className={cn(
        "group relative rounded-xl overflow-hidden cursor-pointer border transition-all duration-150",
        isSelected
          ? "border-brand-500 ring-1 ring-brand-500/50 bg-brand-500/10"
          : "border-white/[0.07] bg-white/[0.03] hover:border-white/15 hover:bg-white/[0.05]"
      )}
    >
      {/* Thumbnail */}
      <div className="aspect-video bg-surface-2 relative overflow-hidden">
        {clip.thumbnail_path ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={`/api/backend/clips/thumbnail/${clip.id}`}
            alt={clip.original_filename}
            className="w-full h-full object-cover"
          />
        ) : (
          <div className="flex h-full items-center justify-center">
            {clip.status === "processing" ? (
              <div className="h-5 w-5 rounded-full border-2 border-brand-400 border-t-transparent animate-spin" />
            ) : (
              <svg className="h-8 w-8 text-white/20" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1}
                  d="M15 10l4.553-2.069A1 1 0 0121 8.87v6.26a1 1 0 01-1.447.894L15 14M3 8a2 2 0 012-2h8a2 2 0 012 2v8a2 2 0 01-2 2H5a2 2 0 01-2-2V8z" />
              </svg>
            )}
          </div>
        )}

        {/* Duration badge */}
        {clip.duration && (
          <span className="absolute bottom-1.5 right-1.5 px-1.5 py-0.5 rounded text-[10px] font-mono bg-black/70 text-white/80">
            {formatTimecode(clip.duration).slice(0, 8)}
          </span>
        )}
      </div>

      {/* Info */}
      <div className="px-2.5 py-2">
        <p className="text-xs font-medium text-white/80 truncate leading-tight">
          {clip.original_filename}
        </p>
        <div className="flex items-center justify-between mt-1.5">
          <span className={cn("badge text-[10px] px-1.5 py-0.5", statusColors[clip.status])}>
            {clip.status}
          </span>
          {clip.width && clip.height && (
            <span className="text-[10px] text-white/30">{clip.width}×{clip.height}</span>
          )}
        </div>
      </div>
    </div>
  );
}
