import axios from "axios";

const client = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "/api",
  timeout: 15000,
});

export async function apiRequest(path, { token, ...options } = {}) {
  const response = await client.request({
    ...options,
    url: path,
    headers: token ? { Authorization: `Bearer ${token}` } : undefined,
  });
  return response.data.data;
}
