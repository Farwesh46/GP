import axios from "axios";

const BACKEND_URL = process.env.NEXT_PUBLIC_BACKEND_URL || "http://127.0.0.1:8000";

export function createApiClient(accessToken?: string) {
  const instance = axios.create({
    baseURL: BACKEND_URL,
    timeout: 120000, // 120s for chatbot (Local AI + Search can be slow)
  });

  instance.interceptors.request.use(
    (config) => {
      if (accessToken && accessToken !== "undefined") {
        config.headers = config.headers ?? {};
        config.headers.Authorization = `Bearer ${accessToken}`;
      } else if (accessToken === "undefined") {
        console.warn("API Client: Attempted to use 'undefined' string as token. Skipping header.");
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
        // Log the 401 for debugging
        console.error("API Client: 401 Unauthorized detected.");

        // Only redirect to login if we have a window AND it's not a transient session issue
        // We check if the current URL is already login to avoid loops
        if (typeof window !== "undefined" && !window.location.pathname.includes("/login")) {
          // Double check: if we have NO token, it was likely the race condition. 
          // Redirecting immediately is too aggressive.
          if (accessToken) {
            window.location.href = "/login";
          }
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
