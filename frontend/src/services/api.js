import axios from "axios";

const client = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "/api",
  timeout: 15000,
  withCredentials: true,
});

export async function apiRequest(path, { token, ...options } = {}) {
  try {
    const response = await client.request({
      ...options,
      url: path,
      headers: token ? { Authorization: `Bearer ${token}` } : undefined,
    });
    return options.responseType === "blob" ? response.data : response.data.data;
  } catch (error) {
    if (error.response?.data instanceof Blob &&
        error.response.headers["content-type"]?.includes("application/json")) {
      error.response.data = JSON.parse(await error.response.data.text());
    }
    throw error;
  }
}
