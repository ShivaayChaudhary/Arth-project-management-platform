import { useEffect, useState } from "react";

import { useAuth } from "../context/AuthContext";
import { apiError } from "../utils/errors";

export function useResource(path) {
  const { request } = useAuth();
  const [version, setVersion] = useState(0);
  const [result, setResult] = useState(null);
  const key = `${path}:${version}`;

  useEffect(() => {
    if (!path) return;
    const controller = new AbortController();
    request(path, { signal: controller.signal })
      .then((data) => {
        if (!controller.signal.aborted) setResult({ key, data });
      })
      .catch((error) => {
        if (!controller.signal.aborted) setResult({ key, error: apiError(error) });
      });
    return () => controller.abort();
  }, [key, path, request]);

  return {
    loading: Boolean(path && result?.key !== key),
    data: result?.key === key ? result.data : undefined,
    error: result?.key === key ? result.error : undefined,
    reload: () => setVersion((value) => value + 1),
  };
}
