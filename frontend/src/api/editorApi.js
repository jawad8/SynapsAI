// frontend/src/api/editorApi.js
import axios from "axios";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

export const editorApi = axios.create({
  baseURL: API_BASE,
});

// If you have auth later, uncomment and set token in localStorage
// editorApi.interceptors.request.use((config) => {
//   const token = localStorage.getItem("access_token");
//   if (token) config.headers.Authorization = `Bearer ${token}`;
//   return config;
// });

export async function fetchEditorLatest(docId) {
  const res = await editorApi.get(`/api/editor/documents/${docId}/latest/`);
  return res.data;
}

export async function bulkSaveBlocks(versionId, blocks) {
  const res = await editorApi.post(`/api/editor/blocks/bulk-save/`, {
    version_id: versionId,
    blocks,
  });
  return res.data;
}

export async function decideSuggestion(suggestionId, decision) {
  const res = await editorApi.post(`/api/editor/suggestions/${suggestionId}/decide/`, {
    decision,
  });
  return res.data;
}