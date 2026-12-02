import { createContext, useCallback, useContext, useEffect, useState } from "react";

import { apiRequest } from "../services/api";
import { apiError } from "../utils/errors";

const AuthContext = createContext(null);
const storageKey = "arth.accessToken";
const emptySession = { token: null, user: null };

export function AuthProvider({ children }) {
  const [session, setSession] = useState(() => ({
    token: sessionStorage.getItem(storageKey),
    user: null,
  }));
  const [sessionError, setSessionError] = useState("");
  const [attempt, setAttempt] = useState(0);
  const { token, user } = session;

  const endSession = useCallback((expectedToken) => {
    if (sessionStorage.getItem(storageKey) === expectedToken) {
      sessionStorage.removeItem(storageKey);
    }
    setSession((previous) => previous.token === expectedToken ? emptySession : previous);
  }, []);

  const request = useCallback(async (path, options) => {
    try {
      return await apiRequest(path, { ...options, token });
    } catch (error) {
      if (error.response?.status === 401) endSession(token);
      throw error;
    }
  }, [endSession, token]);

  useEffect(() => {
    if (!token || user) return;
    const controller = new AbortController();
    request("/auth/me", { signal: controller.signal })
      .then((profile) => {
        if (!controller.signal.aborted) {
          setSession((previous) => previous.token === token ? { token, user: profile } : previous);
        }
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
    sessionStorage.setItem(storageKey, result.access_token);
    setSessionError("");
    setSession({ token: result.access_token, user: profile });
  }

  async function signOut() {
    await request("/auth/logout", { method: "POST" });
    endSession(token);
  }

  function retrySession() {
    setSessionError("");
    setAttempt((value) => value + 1);
  }

  return (
    <AuthContext.Provider value={{
      user, checkingSession: Boolean(token && !user && !sessionError), sessionError,
      signIn, signOut, request, retrySession, clearSession: () => { setSessionError(""); endSession(token); },
    }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
