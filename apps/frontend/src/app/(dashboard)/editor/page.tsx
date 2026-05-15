import type { Metadata } from "next";

export const metadata: Metadata = { title: "Editor" };

export default function EditorPage() {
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
            <button className="btn-icon w-7 h-7 text-xs">+</button>
          </div>
          <div className="flex-1 flex items-center justify-center text-white/25 text-sm p-4 text-center">
            Drop videos here or click + to upload
          </div>
        </aside>

        {/* Preview + Timeline */}
        <div className="flex-1 flex flex-col overflow-hidden">
          {/* Video preview */}
          <div className="flex-1 flex items-center justify-center bg-black min-h-0">
            <div className="text-white/20 text-sm">No clip selected</div>
          </div>

          {/* Playback controls */}
          <div className="flex items-center justify-center gap-4 py-3 border-t border-b border-white/[0.06] bg-surface-1">
            <button className="btn-icon">⏮</button>
            <button className="btn-icon w-10 h-10 bg-brand-500/20 hover:bg-brand-500/40 text-brand-300">▶</button>
            <button className="btn-icon">⏭</button>
            <span className="text-xs text-white/40 font-mono ml-4">00:00:00 / 00:00:00</span>
          </div>

          {/* Timeline */}
          <div className="h-48 flex flex-col border-t border-white/[0.06] bg-surface-1 flex-shrink-0">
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
    </div>
  );
}
