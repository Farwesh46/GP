import axios from "axios";

const BACKEND_URL = process.env.NEXT_PUBLIC_BACKEND_URL || "http://127.0.0.1:8000";

export function createApiClient(accessToken?: string) {
  const instance = axios.create({
    baseURL: BACKEND_URL,
    timeout: 120000,
  });

  instance.interceptors.request.use(
    (config) => {
      if (accessToken) {
        config.headers = config.headers ?? {};
        config.headers.Authorization = `Bearer ${accessToken}`;
      }
      return config;
    },
    (error) => {
      return Promise.reject(error);
    }
  );

  instance.interceptors.response.use(
    (response) => response,
    (error) => {
      if (error.response?.status === 401) {
        // Token expired or invalid
        if (typeof window !== "undefined") {
          window.location.href = "/login";
        }
      }
      return Promise.reject(error);
    }
  );

  return instance;
}

export const extractErrorMessage = (error: any): string => {
  if (!error) return "An unknown error occurred";

  // Handle Axios response
  if (error.response?.data) {
    const data = error.response.data;

    // Check for 'detail' field (FastAPI standard)
    if (data.detail) {
      if (typeof data.detail === "string") return data.detail;
      if (Array.isArray(data.detail)) {
        // Pydantic validation error list
        return data.detail.map((e: any) => e.msg || "Invalid input").join(", ");
      }
      if (typeof data.detail === "object") return JSON.stringify(data.detail);
    }

    // Check for 'message' field
    if (data.message) return data.message;
  }

  // Fallback to error message
  return error.message || "Network error";
};
