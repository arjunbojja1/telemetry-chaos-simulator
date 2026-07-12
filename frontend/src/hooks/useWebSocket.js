import { useState, useEffect, useRef, useCallback } from "react";

export function useWebSocket(url) {
  const [messages, setMessages] = useState([]);
  const [readyState, setReadyState] = useState(WebSocket.CONNECTING);
  const [lastError, setLastError] = useState(null);
  const wsRef = useRef(null);
  const retryDelay = useRef(1000);
  const reconnectTimer = useRef(null);
  const shouldReconnect = useRef(true);

  const connect = useCallback(() => {
    const ws = new WebSocket(url);
    wsRef.current = ws;

    ws.onopen = () => {
      setReadyState(WebSocket.OPEN);
      setLastError(null);
      retryDelay.current = 1000;
    };

    ws.onmessage = (evt) => {
      try {
        const msg = JSON.parse(evt.data);
        setMessages((prev) => [msg, ...prev].slice(0, 500));
      } catch {
        setLastError("Received malformed telemetry data");
      }
    };

    ws.onclose = () => {
      setReadyState(WebSocket.CLOSED);
      if (!shouldReconnect.current) return;
      reconnectTimer.current = setTimeout(
        connect,
        Math.min(retryDelay.current, 30000)
      );
      retryDelay.current = Math.min(retryDelay.current * 2, 30000);
    };

    ws.onerror = () => {
      setLastError("Telemetry connection failed");
      ws.close();
    };
  }, [url]);

  useEffect(() => {
    shouldReconnect.current = true;
    connect();
    return () => {
      shouldReconnect.current = false;
      if (reconnectTimer.current) clearTimeout(reconnectTimer.current);
      if (wsRef.current) wsRef.current.close();
    };
  }, [connect]);

  const clearMessages = useCallback(() => setMessages([]), []);

  return { messages, readyState, lastError, clearMessages };
}
