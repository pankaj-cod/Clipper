import Link from "next/link";

export default function HomePage() {
  return (
    <main className="relative flex min-h-screen flex-col items-center justify-center overflow-hidden bg-grid px-6">
      {/* Ambient glow blobs */}
      <div className="pointer-events-none absolute -top-40 left-1/2 -translate-x-1/2 h-[600px] w-[600px] rounded-full bg-brand-500/10 blur-[120px]" />
      <div className="pointer-events-none absolute bottom-0 right-0 h-[400px] w-[400px] rounded-full bg-accent-purple/10 blur-[100px]" />

      <div className="relative z-10 text-center animate-fade-in">
        {/* Logo */}
        <div className="mx-auto mb-8 flex h-16 w-16 items-center justify-center rounded-2xl bg-gradient-to-br from-brand-500 to-accent-purple shadow-glow">
          <svg viewBox="0 0 24 24" fill="none" className="h-8 w-8 text-white" stroke="currentColor" strokeWidth="2">
            <polygon points="5 3 19 12 5 21 5 3" />
          </svg>
        </div>

        <h1 className="text-5xl font-extrabold tracking-tight sm:text-7xl">
          <span className="text-gradient">Clipper</span>
        </h1>
        <p className="mt-5 max-w-xl text-lg text-white/50 leading-relaxed">
          AI-powered video editing. Transcribe, search, and edit your footage
          using natural language — instantly.
        </p>

        <div className="mt-10 flex flex-col items-center gap-4 sm:flex-row sm:justify-center">
          <Link href="/projects" className="btn-primary text-base px-7 py-3">
            Open Editor →
          </Link>
          <Link href="/login" className="btn-ghost text-base px-7 py-3">
            Sign in
          </Link>
        </div>

        {/* Feature pills */}
        <div className="mt-14 flex flex-wrap justify-center gap-3 text-sm">
          {[
            "WhisperX Transcription",
            "LangGraph AI Agent",
            "pgvector Semantic Search",
            "FFmpeg Export",
            "Real-time Collaboration",
          ].map((f) => (
            <span key={f} className="badge badge-blue px-3 py-1">{f}</span>
          ))}
        </div>
      </div>
    </main>
  );
}
