/**
 * useWebSocket — manages a per-project WebSocket connection
 * and exposes event sending + reactive message state.
 */
"use client";

import { useCallback, useEffect, useRef, useState } from "react";

const WS_URL = process.env.NEXT_PUBLIC_WS_URL ?? "ws://localhost:8000";

export type WSEvent = {
  type: string;
  payload: Record<string, unknown>;
};

type ReadyState = "connecting" | "open" | "closing" | "closed";

interface UseWebSocketOptions {
  projectId: string;
  onEvent?: (event: WSEvent) => void;
  enabled?: boolean;
}

export function useWebSocket({ projectId, onEvent, enabled = true }: UseWebSocketOptions) {
  const ws = useRef<WebSocket | null>(null);
  const reconnectTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const [readyState, setReadyState] = useState<ReadyState>("closed");
  const [lastEvent, setLastEvent] = useState<WSEvent | null>(null);

  const connect = useCallback(() => {
    if (!enabled || !projectId) return;

    const token =
      typeof window !== "undefined" ? localStorage.getItem("access_token") : null;
    const url = `${WS_URL}/ws/project/${projectId}${token ? `?token=${token}` : ""}`;

    const socket = new WebSocket(url);
    ws.current = socket;
    setReadyState("connecting");

    socket.onopen = () => setReadyState("open");

    socket.onmessage = (e) => {
      try {
        const event: WSEvent = JSON.parse(e.data);
        setLastEvent(event);
        onEvent?.(event);
      } catch {
        // ignore malformed messages
      }
    };

    socket.onerror = () => setReadyState("closed");

    socket.onclose = () => {
      setReadyState("closed");
      // Exponential back-off reconnect
      reconnectTimer.current = setTimeout(() => connect(), 3_000);
    };
  }, [projectId, enabled, onEvent]);

  useEffect(() => {
    connect();
    return () => {
      ws.current?.close();
      if (reconnectTimer.current) clearTimeout(reconnectTimer.current);
    };
  }, [connect]);

  const send = useCallback((type: string, payload: Record<string, unknown> = {}) => {
    if (ws.current?.readyState === WebSocket.OPEN) {
      ws.current.send(JSON.stringify({ type, payload }));
    }
  }, []);

  const sendAICommand = useCallback(
    (instruction: string, timeline: unknown) =>
      send("ai.command", { instruction, timeline }),
    [send]
  );

  const sendTimelineUpdate = useCallback(
    (data: unknown) => send("timeline.update", { data }),
    [send]
  );

  const ping = useCallback(() => send("ping"), [send]);

  return { readyState, lastEvent, send, sendAICommand, sendTimelineUpdate, ping };
}
