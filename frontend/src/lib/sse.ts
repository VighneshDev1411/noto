"use client";

import { useCallback, useEffect, useRef, useState } from "react";

export interface SSEEvent {
  event: string;
  data: Record<string, unknown>;
}

export function useSSE(onEvent: (event: SSEEvent) => void): { connected: boolean } {
  const [connected, setConnected] = useState(false);
  const onEventRef = useRef(onEvent);
  onEventRef.current = onEvent;

  const connect = useCallback(() => {
    const token = localStorage.getItem("access_token");
    if (!token) return null;

    const apiOrigin = process.env.NEXT_PUBLIC_API_URL || "";
    const es = new EventSource(`${apiOrigin}/api/v1/events/stream?token=${encodeURIComponent(token)}`);

    es.onopen = () => setConnected(true);
    es.onerror = () => {
      setConnected(false);
      es.close();
      setTimeout(() => connect(), 5000);
    };

    const eventTypes = ["review_started", "review_completed", "review_failed"];
    for (const type of eventTypes) {
      es.addEventListener(type, (e: MessageEvent) => {
        try {
          const data = JSON.parse(e.data) as Record<string, unknown>;
          onEventRef.current({ event: type, data });
        } catch {
          // ignore parse errors
        }
      });
    }

    return es;
  }, []);

  useEffect(() => {
    const es = connect();
    return () => es?.close();
  }, [connect]);

  return { connected };
}
