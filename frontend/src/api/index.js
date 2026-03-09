import axios from "axios";

const API = axios.create({
  baseURL: "http://127.0.0.1:8000/api/",
});

// Attach access token automatically
API.interceptors.request.use((config) => {
  const auth = JSON.parse(localStorage.getItem("auth"));
  if (auth?.access) {
    config.headers.Authorization = `Bearer ${auth.access}`;
  }
  return config;
});

// Auto refresh token
API.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;

    if (
      error.response?.status === 401 &&
      !originalRequest._retry
    ) {
      originalRequest._retry = true;

      const auth = JSON.parse(localStorage.getItem("auth"));

      if (!auth?.refresh) {
        localStorage.removeItem("auth");
        window.location.href = "/login";
        return Promise.reject(error);
      }

      try {
        const res = await axios.post(
          "http://127.0.0.1:8000/api/token/refresh/",
          { refresh: auth.refresh }
        );

        const newAuth = {
          ...auth,
          access: res.data.access,
        };

        localStorage.setItem("auth", JSON.stringify(newAuth));

        originalRequest.headers.Authorization =
          `Bearer ${res.data.access}`;

        return API(originalRequest);
      } catch (err) {
        localStorage.removeItem("auth");
        window.location.href = "/login";
      }
    }

    return Promise.reject(error);
  }
);

export default API;