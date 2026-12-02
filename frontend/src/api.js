
import axios from "axios";

const API = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "http://127.0.0.1:8000",
  headers: {
    "Content-Type": "application/json",
  },
});

// Attach JWT token to every request
API.interceptors.request.use((config) => {
  const token = localStorage.getItem("token");

  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }

  return config;
});

// Authentication APIs
export const registerUser = async (data) => {
  const response = await API.post("/auth/register", data);
  return response.data;
};

export const loginUser = async (data) => {
  const response = await API.post("/auth/login", data);
  return response.data;
};

// Conversation APIs
export const getConversations = async () => {
  const response = await API.get("/chat/conversations");
  return response.data;
};

export const createConversation = async () => {
  const response = await API.post("/chat/conversations");
  return response.data;
};

// Message APIs
export const getMessages = async (conversationId) => {
  const response = await API.get(
    `/chat/conversations/${conversationId}/messages`
  );

  return response.data;
};

export const sendMessage = async (conversationId, content) => {
  const response = await API.post(
    `/chat/conversations/${conversationId}/messages`,
    { content }
  );

  return response.data;
};

export default API;


export const logoutUser = async () => {
  const response = await API.post("/auth/logout");
  return response.data;
};