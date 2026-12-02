import { useEffect, useState } from "react";
import {
  BrainCircuit,
  Plus,
  Send,
  LogOut,
  MessageSquare,
  Menu,
  X,
  LoaderCircle,
  User,
} from "lucide-react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import {
  registerUser,
  loginUser,
  getConversations,
  createConversation,
  getMessages,
  sendMessage,
  logoutUser,
} from "./api";

export default function App() {
  const [token, setToken] = useState(localStorage.getItem("token"));
  const [authMode, setAuthMode] = useState("login");

  const [email, setEmail] = useState("user@example.com");
  const [password, setPassword] = useState("stringst");

  const [conversations, setConversations] = useState([]);
  const [activeChat, setActiveChat] = useState(null);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");

  const [loading, setLoading] = useState(false);
  const [authLoading, setAuthLoading] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [error, setError] = useState("");

  // Load conversations after login
  useEffect(() => {
    if (token) {
      loadConversations();
    }
  }, [token]);

  const loadConversations = async () => {
    try {
      const data = await getConversations();
      setConversations(data);
    } catch (err) {
      if (err.response?.status === 401) {
        localStorage.removeItem("token");
        setToken(null);
        setConversations([]);
        setActiveChat(null);
        setMessages([]);
        return;
      }

      console.error(err);
    }
  };

  // Login / Register
  const handleAuth = async (e) => {
    e.preventDefault();
    setError("");
    setAuthLoading(true);

    try {
      const payload = { email, password };

      if (authMode === "register") {
        await registerUser(payload);
      }

      const data = await loginUser(payload);

      localStorage.setItem("token", data.access_token);
      setToken(data.access_token);
    } catch (err) {
      setError(err.response?.data?.detail || "Authentication failed");
    } finally {
      setAuthLoading(false);
    }
  };

  // Create new conversation
  const handleNewChat = async () => {
    try {
      const data = await createConversation();

      setConversations((prev) => [data, ...prev]);
      setActiveChat(data);
      setMessages([]);
      setInput("");
    } catch (err) {
      console.error(err);
      setError("Could not create conversation");
    }
  };

  // Open existing conversation
  const openChat = async (chat) => {
    setActiveChat(chat);
    setMessages([]);

    try {
      const data = await getMessages(chat.id);
      setMessages(data);
    } catch (err) {
      console.error(err);
      setError("Could not load messages");
    }
  };

  // Send message
  const handleSend = async (e) => {
    e.preventDefault();

    const content = input.trim();

    if (!content || !activeChat || loading) return;

    setInput("");
    setError("");

    setMessages((prev) => [...prev, { role: "user", content }]);

    setLoading(true);

    try {
      const response = await sendMessage(activeChat.id, content);

      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: response.content,
          source: response.source,
        },
      ]);

      loadConversations();
    } catch (err) {
      console.error(err);
      setError(err.response?.data?.detail || "Failed to send message");
    } finally {
      setLoading(false);
    }
  };

  // Logout
  const handleLogout = async () => {
    try {
      await logoutUser();
    } catch (err) {
      console.error("Logout API error:", err);
    } finally {
      localStorage.removeItem("token");

      setToken(null);
      setConversations([]);
      setMessages([]);
      setActiveChat(null);
      setInput("");
    }
  };

  // Authentication screen
  if (!token) {
    return (
      <div className="min-h-screen bg-slate-950 flex items-center justify-center p-4">
        <div className="w-full max-w-md bg-slate-900 border border-slate-800 rounded-2xl p-8 shadow-xl">
          <div className="flex justify-center mb-6">
            <div className="bg-violet-600 p-3 rounded-xl">
              <BrainCircuit size={32} className="text-white" />
            </div>
          </div>

          <h1 className="text-3xl font-bold text-white text-center">
            ML Tutor
          </h1>

          <p className="text-slate-400 text-center mt-2 mb-8">
            Your personal AI learning assistant
          </p>

          <form onSubmit={handleAuth} className="space-y-4">
            <input
              type="email"
              placeholder="Email address"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
              className="w-full bg-slate-800 border border-slate-700 rounded-lg px-4 py-3 text-white outline-none focus:border-violet-500"
            />

            <input
              type="password"
              placeholder="Password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              className="w-full bg-slate-800 border border-slate-700 rounded-lg px-4 py-3 text-white outline-none focus:border-violet-500"
            />

            {error && <p className="text-red-400 text-sm">{error}</p>}

            <button
              type="submit"
              disabled={authLoading}
              className="w-full bg-violet-600 hover:bg-violet-700 text-white py-3 rounded-lg font-semibold flex justify-center items-center gap-2"
            >
              {authLoading && (
                <LoaderCircle className="animate-spin" size={18} />
              )}
              {authMode === "login" ? "Login" : "Create Account"}
            </button>
          </form>

          <p className="text-center text-slate-400 mt-6 text-sm">
            {authMode === "login"
              ? "Don't have an account?"
              : "Already have an account?"}

            <button
              onClick={() => {
                setAuthMode(authMode === "login" ? "register" : "login");
                setError("");
              }}
              className="text-violet-400 ml-2 hover:underline"
            >
              {authMode === "login" ? "Register" : "Login"}
            </button>
          </p>
        </div>
      </div>
    );
  }

  // Main chat application
  return (
    <div className="h-screen bg-slate-950 flex overflow-hidden text-white">
      {/* Sidebar */}
      {sidebarOpen && (
        <aside className="w-72 bg-slate-900 border-r border-slate-800 flex flex-col shrink-0">
          <div className="p-5 flex items-center gap-3">
            <BrainCircuit className="text-violet-400" size={30} />
            <h1 className="text-xl font-bold">ML Tutor</h1>
          </div>

          <div className="px-4">
            <button
              onClick={handleNewChat}
              className="w-full flex items-center gap-3 bg-violet-600 hover:bg-violet-700 p-3 rounded-lg font-medium"
            >
              <Plus size={20} />
              New Chat
            </button>
          </div>

          <div className="p-4 mt-4 flex-1 overflow-y-auto">
            <p className="text-xs text-slate-500 font-semibold mb-3">
              YOUR CONVERSATIONS
            </p>

            <div className="space-y-2">
              {conversations.map((chat) => (
                <button
                  key={chat.id}
                  onClick={() => openChat(chat)}
                  className={`w-full text-left flex items-center gap-3 p-3 rounded-lg text-sm transition ${
                    activeChat?.id === chat.id
                      ? "bg-slate-700 text-white"
                      : "text-slate-400 hover:bg-slate-800 hover:text-white"
                  }`}
                >
                  <MessageSquare size={17} />
                  <span className="truncate">{chat.title || "New Chat"}</span>
                </button>
              ))}
            </div>
          </div>

          <div className="border-t border-slate-800 p-4">
            <button
              onClick={handleLogout}
              className="flex items-center gap-3 text-slate-400 hover:text-red-400"
            >
              <LogOut size={19} />
              Logout
            </button>
          </div>
        </aside>
      )}

      {/* Chat area */}
      <main className="flex-1 flex flex-col min-w-0">
        {/* Header */}
        <header className="h-16 border-b border-slate-800 flex items-center px-5 gap-4">
          <button onClick={() => setSidebarOpen(!sidebarOpen)}>
            {sidebarOpen ? <X size={21} /> : <Menu size={21} />}
          </button>

          <h2 className="font-semibold">{activeChat?.title || "New Chat"}</h2>
        </header>

        {/* Messages */}
        <div className="flex-1 overflow-y-auto p-4 md:p-8">
          <div className="max-w-3xl mx-auto space-y-6">
            {!activeChat && (
              <div className="h-full min-h-96 flex flex-col items-center justify-center text-center">
                <BrainCircuit size={55} className="text-violet-400 mb-5" />

                <h2 className="text-3xl font-bold mb-3">
                  What do you want to learn?
                </h2>

                <p className="text-slate-400">
                  Ask me anything about Machine Learning, Deep Learning, RAG or
                  Agentic AI.
                </p>

                <button
                  onClick={handleNewChat}
                  className="mt-6 bg-violet-600 px-5 py-3 rounded-lg hover:bg-violet-700"
                >
                  Start a conversation
                </button>
              </div>
            )}

            {messages.map((message, index) => (
              <div
                key={message.id || index}
                className={`flex gap-3 ${
                  message.role === "user" ? "justify-end" : "justify-start"
                }`}
              >
                {message.role === "assistant" && (
                  <div className="w-9 h-9 rounded-full bg-violet-600 flex items-center justify-center shrink-0">
                    <BrainCircuit size={20} />
                  </div>
                )}

                <div
                  className={`max-w-[85%] rounded-2xl p-4 ${
                    message.role === "user" ? "bg-violet-600" : "bg-slate-800"
                  }`}
                >
                  <div className="markdown-content text-sm leading-7">
                    <ReactMarkdown remarkPlugins={[remarkGfm]}>
                      {message.content}
                    </ReactMarkdown>
                  </div>

                  {message.source && (
                    <p className="text-xs text-violet-300 mt-3 border-t border-slate-600 pt-2">
                      Source: {message.source}
                    </p>
                  )}
                </div>

                {message.role === "user" && (
                  <div className="w-9 h-9 rounded-full bg-slate-700 flex items-center justify-center shrink-0">
                    <User size={19} />
                  </div>
                )}
              </div>
            ))}

            {loading && (
              <div className="flex items-center gap-3 text-slate-400">
                <BrainCircuit className="text-violet-400" />
                <LoaderCircle className="animate-spin" size={18} />
                <span className="text-sm">Thinking...</span>
              </div>
            )}

            {error && <p className="text-red-400 text-sm">{error}</p>}
          </div>
        </div>

        {/* Input */}
        <div className="p-4 md:p-6 border-t border-slate-800">
          <form
            onSubmit={handleSend}
            className="max-w-3xl mx-auto flex gap-3 bg-slate-800 p-2 rounded-xl border border-slate-700"
          >
            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              disabled={!activeChat || loading}
              placeholder={
                activeChat ? "Ask your ML Tutor..." : "Start a new chat first"
              }
              className="flex-1 bg-transparent px-3 outline-none text-white placeholder:text-slate-500"
            />

            <button
              type="submit"
              disabled={!activeChat || loading || !input.trim()}
              className="bg-violet-600 hover:bg-violet-700 disabled:opacity-40 p-3 rounded-lg"
            >
              <Send size={19} />
            </button>
          </form>

          <p className="text-center text-xs text-slate-500 mt-3">
            ML Tutor can make mistakes. Verify important information.
          </p>
        </div>
      </main>
    </div>
  );
}
