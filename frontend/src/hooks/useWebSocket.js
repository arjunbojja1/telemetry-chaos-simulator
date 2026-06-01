import { useState, useEffect, useRef, useCallback } from "react";

export function useWebSocket(url) {
  const [messages, setMessages] = useState([]);
  const [readyState, setReadyState] = useState(WebSocket.CONNECTING);
  const wsRef = useRef(null);
  const retryDelay = useRef(1000);

  const connect = useCallback(() => {
    const ws = new WebSocket(url);
    wsRef.current = ws;

    ws.onopen = () => {
      setReadyState(WebSocket.OPEN);
      retryDelay.current = 1000;
    };

    ws.onmessage = (evt) => {
      try {
        const msg = JSON.parse(evt.data);
        setMessages((prev) => [msg, ...prev].slice(0, 500));
      } catch {}
    };

    ws.onclose = () => {
      setReadyState(WebSocket.CLOSED);
      setTimeout(connect, Math.min(retryDelay.current, 30000));
      retryDelay.current = Math.min(retryDelay.current * 2, 30000);
    };

    ws.onerror = () => ws.close();
  }, [url]);

  useEffect(() => {
    connect();
    return () => {
      if (wsRef.current) wsRef.current.close();
    };
  }, [connect]);

  const clearMessages = useCallback(() => setMessages([]), []);

  return { messages, readyState, clearMessages };
}
