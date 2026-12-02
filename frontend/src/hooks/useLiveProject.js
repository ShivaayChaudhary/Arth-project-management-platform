import { useEffect, useRef, useState } from "react";
import { useAuth } from "../context/AuthContext";

export function useLiveProject(projectId, onChange) {
  const { socketToken, request } = useAuth();
  const callback = useRef(onChange);
  const [connected, setConnected] = useState(false);
  useEffect(() => { callback.current = onChange; }, [onChange]);

  useEffect(() => {
    if (!socketToken) return;
    const base = new URL(import.meta.env.VITE_API_BASE_URL || "/api", window.location.href);
    base.protocol = base.protocol === "https:" ? "wss:" : "ws:";
    base.pathname = `${base.pathname.replace(/\/$/, "")}/projects/${projectId}/live`;
    let socket;
    let retry;
    let stopped = false;
    let version;

    function connect() {
      socket = new WebSocket(base);
      socket.onopen = () => socket.send(socketToken);
      socket.onmessage = ({ data }) => {
        const nextVersion = JSON.parse(data).version;
        setConnected(true);
        if (version !== undefined && version !== nextVersion) callback.current();
        version = nextVersion;
      };
      socket.onclose = ({ code }) => {
        if (stopped) return;
        setConnected(false);
        if (code === 4401) {
          request("/auth/me").catch(() => {});
        } else if (code === 4403) {
          callback.current();
        } else {
          retry = window.setTimeout(connect, 3000);
        }
      };
    }

    connect();
    return () => {
      stopped = true;
      setConnected(false);
      window.clearTimeout(retry);
      socket.close();
    };
  }, [projectId, request, socketToken]);

  return connected;
}
