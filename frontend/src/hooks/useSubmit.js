import { useState } from "react";
import { apiError } from "../utils/errors";

export function useSubmit() {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function run(action) {
    setError("");
    setBusy(true);
    try {
      await action();
    } catch (failure) {
      setError(apiError(failure));
    } finally {
      setBusy(false);
    }
  }

  return { busy, error, run, clearError: () => setError("") };
}
