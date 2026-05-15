import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: {
    default: "Clipper — AI Video Editor",
    template: "%s | Clipper",
  },
  description:
    "AI-powered video editing platform. Transcribe, search, and edit your video clips with natural language.",
  keywords: ["video editor", "AI", "transcription", "WhisperX", "timeline"],
  authors: [{ name: "Clipper Team" }],
  metadataBase: new URL(process.env.NEXT_PUBLIC_APP_URL ?? "http://localhost:3000"),
  openGraph: {
    type: "website",
    siteName: "Clipper",
    title: "Clipper — AI Video Editor",
    description: "Edit videos faster with AI-powered transcription and natural language commands.",
  },
  robots: { index: false, follow: false }, // flip to true in production
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="dark">
      <body className="min-h-screen bg-surface-0 text-white antialiased">
        {children}
      </body>
    </html>
  );
}
