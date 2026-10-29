"use client";

import { useEffect, useRef, useState } from "react";

export interface SSEEvent {
  event: string;
  data: Record<string, unknown>;
}

const EVENT_TYPES = ["review_started", "review_completed", "review_failed"];
const BASE_DELAY_MS = 2000;
const MAX_DELAY_MS = 60000;
const MAX_ATTEMPTS = 8;

export function useSSE(onEvent: (event: SSEEvent) => void): { connected: boolean } {
  const [connected, setConnected] = useState(false);
  const onEventRef = useRef(onEvent);
  onEventRef.current = onEvent;

  useEffect(() => {
    let source: EventSource | null = null;
    let timer: ReturnType<typeof setTimeout> | null = null;
    let attempts = 0;
    let disposed = false;

    const connect = () => {
      const token = localStorage.getItem("access_token");
      if (!token || disposed) return;

      const apiOrigin = process.env.NEXT_PUBLIC_API_URL || "";
      source = new EventSource(`${apiOrigin}/api/v1/events/stream?token=${encodeURIComponent(token)}`);

      source.onopen = () => {
        attempts = 0;
        setConnected(true);
      };

      source.onerror = () => {
        setConnected(false);
        source?.close();
        source = null;
        if (disposed || attempts >= MAX_ATTEMPTS) return;
        const delay = Math.min(BASE_DELAY_MS * 2 ** attempts, MAX_DELAY_MS);
        attempts += 1;
        timer = setTimeout(connect, delay);
      };

      for (const type of EVENT_TYPES) {
        source.addEventListener(type, (e: MessageEvent) => {
          try {
            const data = JSON.parse(e.data) as Record<string, unknown>;
            onEventRef.current({ event: type, data });
          } catch {
            return;
          }
        });
      }
    };

    connect();

    return () => {
      disposed = true;
      if (timer) clearTimeout(timer);
      source?.close();
    };
  }, []);

  return { connected };
}
