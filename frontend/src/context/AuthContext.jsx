import { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";

import { apiRequest } from "../services/api";
import { apiError } from "../utils/errors";

const AuthContext = createContext(null);
const storageKey = "arth.accessToken";

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => sessionStorage.getItem(storageKey));
  const [user, setUser] = useState(null);
  const [sessionError, setSessionError] = useState("");
  const [attempt, setAttempt] = useState(0);
  const access = useRef(token);
  const refreshing = useRef(null);
  const generation = useRef(0);

  const storeToken = useCallback((value) => {
    access.current = value;
    if (value) sessionStorage.setItem(storageKey, value);
    else sessionStorage.removeItem(storageKey);
    setToken(value);
  }, []);

  const clearSession = useCallback(() => {
    generation.current += 1;
    storeToken(null);
    setUser(null);
    setSessionError("");
  }, [storeToken]);

  const refresh = useCallback(() => {
    if (!refreshing.current) {
      const started = generation.current;
      const rotate = () => apiRequest("/auth/refresh", { method: "POST", token: access.current });
      const pending = navigator.locks ? navigator.locks.request("arth-refresh", rotate) : rotate();
      refreshing.current = pending.then(({ access_token }) => {
        if (generation.current !== started) throw new Error("Session changed.");
        storeToken(access_token);
        return access_token;
      }).finally(() => { refreshing.current = null; });
    }
    return refreshing.current;
  }, [storeToken]);

  const request = useCallback(async (path, options) => {
    const original = access.current;
    const started = generation.current;
    try {
      return await apiRequest(path, { ...options, token: original });
    } catch (error) {
      if (error.response?.status !== 401 || generation.current !== started) throw error;
      let updated;
      try {
        updated = access.current !== original ? access.current : await refresh();
      } catch (failure) {
        if (failure.response?.status === 401 && generation.current === started) clearSession();
        throw failure;
      }
      if (generation.current !== started) throw error;
      return apiRequest(path, { ...options, token: updated });
    }
  }, [clearSession, refresh]);

  useEffect(() => {
    if (!token || user) return;
    const controller = new AbortController();
    request("/auth/me", { signal: controller.signal })
      .then((profile) => {
        if (!controller.signal.aborted) setUser(profile);
      })
      .catch((error) => {
        if (!controller.signal.aborted && error.response?.status !== 401) {
          setSessionError(apiError(error));
        }
      });
    return () => controller.abort();
  }, [attempt, request, token, user]);

  async function signIn(credentials) {
    const result = await apiRequest("/auth/login", { method: "POST", data: credentials });
    const profile = await apiRequest("/auth/me", { token: result.access_token });
    generation.current += 1;
    storeToken(result.access_token);
    setSessionError("");
    setUser(profile);
  }

  async function signOut() {
    await request("/auth/logout", { method: "POST" });
    clearSession();
  }

  function retrySession() {
    setSessionError("");
    setAttempt((value) => value + 1);
  }

  return (
    <AuthContext.Provider value={{
      user, checkingSession: Boolean(token && !user && !sessionError), sessionError,
      signIn, signOut, request, retrySession, clearSession, socketToken: token,
    }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
