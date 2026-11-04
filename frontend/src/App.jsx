import { useEffect, useRef, useState } from "react";
import "./App.css";

function App() {
  const [conversations, setConversations] = useState(() => {
    try {
      return JSON.parse(
        localStorage.getItem("self-healing-rag-chats") || "[]"
      );
    } catch {
      return [];
    }
  });

  const [activeChatId, setActiveChatId] = useState(null);
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [selectedFile, setSelectedFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [uploadStatus, setUploadStatus] = useState("");
  const [documentsByChat, setDocumentsByChat] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem("self-healing-rag-documents-by-chat") || "{}");
    } catch {
      return {};
    }
  });
  const uploadedDocuments = activeChatId ? (documentsByChat[activeChatId] || []) : [];
  const fileInputRef = useRef(null);
  const messagesEndRef = useRef(null);
  const [theme, setTheme] = useState(
    () => localStorage.getItem("self-healing-rag-theme") || "light"
  );

  useEffect(() => {
    localStorage.setItem(
      "self-healing-rag-chats",
      JSON.stringify(conversations)
    );
  }, [conversations]);

  useEffect(() => {
    localStorage.setItem("self-healing-rag-theme", theme);
  }, [theme]);

  useEffect(() => {
    localStorage.setItem(
      "self-healing-rag-documents-by-chat",
      JSON.stringify(documentsByChat)
    );
  }, [documentsByChat]);

  useEffect(() => {
    setSelectedFile(null);
    setUploadStatus("");
    if (fileInputRef.current) fileInputRef.current.value = "";
  }, [activeChatId]);
  
  useEffect(() => {
  messagesEndRef.current?.scrollIntoView({
    behavior: "smooth",
    block: "end",
  });
}, [messages]);

  function saveConversation(chatId, updatedMessages) {
    setConversations((previous) =>
      previous.map((chat) =>
        chat.id === chatId
          ? {
              ...chat,
              messages: updatedMessages,
              title:
                chat.title === "New conversation" &&
                updatedMessages.length > 0
                  ? updatedMessages[0].question.slice(0, 35)
                  : chat.title,
              updatedAt: Date.now(),
            }
          : chat
      )
    );
  }

async function handleAsk(event) {
  event.preventDefault();

  const currentQuestion = question.trim();
  if (!currentQuestion || loading) return;

  const chatId = activeChatId || crypto.randomUUID();
  const messageId = crypto.randomUUID();

  const userMessage = {
    id: messageId,
    question: currentQuestion,
    answer: null,
    verified: false,
    status: "loading",
  };

  const updatedMessages = [...messages, userMessage];

  setActiveChatId(chatId);
  setMessages(updatedMessages);
  setQuestion("");
  setError("");
  setLoading(true);

  // Create a conversation if needed, then save the question.
  setConversations((previous) => {
    const existingChat = previous.find((chat) => chat.id === chatId);

    if (!existingChat) {
      return [
        {
          id: chatId,
          title: currentQuestion.slice(0, 35),
          messages: updatedMessages,
          updatedAt: Date.now(),
        },
        ...previous,
      ];
    }

    return previous.map((chat) =>
      chat.id === chatId
        ? {
            ...chat,
            title:
              chat.messages.length === 0
                ? currentQuestion.slice(0, 35)
                : chat.title,
            messages: updatedMessages,
            updatedAt: Date.now(),
          }
        : chat
    );
  });

  function updateLastMessage(updatedMessage) {
    const finalMessages = updatedMessages.map((message) =>
      message.id === messageId ? updatedMessage : message
    );

    setMessages(finalMessages);
    saveConversation(chatId, finalMessages);
  }

  try {
    const response = await fetch("http://127.0.0.1:8000/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question: currentQuestion, chat_id: chatId, }),
    });

    if (!response.ok) {
      throw new Error(`Backend request failed (${response.status}).`);
    }

    const data = await response.json();

    updateLastMessage({
      ...userMessage,
      answer: data.answer || data.message,
      verified: data.verified === true,
      status: "complete",
    });
  } catch (err) {
    console.error("Request failed:", err);

    setError("Couldn't complete the request. Check the backend.");

    updateLastMessage({
      ...userMessage,
      answer: "This request could not be completed.",
      status: "failed",
    });
  } finally {
    setLoading(false);
  }
}


async function handleDeleteDocument(document) {
  if (uploading || loading) return;

  const confirmed = window.confirm(
    `Delete "${document.file_name}" and all its stored chunks?`
  );

  if (!confirmed) return;

  try {
    const response = await fetch(
      `http://127.0.0.1:8000/chats/${encodeURIComponent(activeChatId)}/documents/${encodeURIComponent(document.document_id)}`,
      { method: "DELETE" }
    );

    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.detail || "Document deletion failed.");
    }

    setDocumentsByChat((previous) => ({
      ...previous,
      [activeChatId]: (previous[activeChatId] || []).filter(
        (item) => item.document_id !== document.document_id
      ),
    }));

    setUploadStatus(
      `Document deleted. ${data.chunks_deleted} chunk(s) removed.`
    );
  } catch (error) {
    console.error("Document deletion failed:", error);
    setUploadStatus(error.message || "Could not delete document.");
  }
}

  function handleFileSelection(event) {
    const file = event.target.files?.[0];
    setUploadStatus("");
    if (file) setSelectedFile(file);
  }

  async function handleUpload() {
    if (!selectedFile || uploading) return;

    const extension = selectedFile.name.toLowerCase().split(".").pop();
    if (!["pdf", "txt"].includes(extension)) {
      setUploadStatus("Please choose a PDF or TXT file.");
      return;
    }

    // If no conversation is active, create one so the document has a chat to belong to.
    let chatId = activeChatId;
    if (!chatId) {
      const newChat = {
        id: crypto.randomUUID(),
        title: "New conversation",
        messages: [],
        updatedAt: Date.now(),
      };
      chatId = newChat.id;
      setConversations((previous) => [newChat, ...previous]);
      setActiveChatId(chatId);
      setMessages([]);
    }

    const formData = new FormData();
    formData.append("file", selectedFile);
    formData.append("chat_id", chatId);
    setUploading(true);
    setUploadStatus("");

    try {
      const response = await fetch("http://127.0.0.1:8000/upload", {
        method: "POST",
        body: formData,
      });
      const data = await response.json().catch(() => ({}));

      if (!response.ok) {
        throw new Error(data.detail || `Upload failed (${response.status}).`);
      }

      const savedDocument = {
        document_id: data.document_id,
        file_name: data.file_name || selectedFile.name,
        chunks_stored: data.chunks_stored,
      };
      setDocumentsByChat((previous) => {
        const currentDocuments = previous[chatId] || [];
        const withoutDuplicate = currentDocuments.filter(
          (document) => document.document_id !== data.document_id
        );
        return {
          ...previous,
          [chatId]: [savedDocument, ...withoutDuplicate],
        };
      });
      setUploadStatus(
        `Uploaded successfully! ${data.chunks_stored} chunk(s) stored.`
      );
      setSelectedFile(null);
      if (fileInputRef.current) fileInputRef.current.value = "";
    } catch (err) {
      console.error("Upload failed:", err);
      setUploadStatus(err.message || "Upload failed. Check that the backend is running.");
    } finally {
      setUploading(false);
    }
  }

  function startNewChat() {
  if (loading) return;

  const newChat = {
    id: crypto.randomUUID(),
    title: "New conversation",
    messages: [],
    updatedAt: Date.now(),
  };

  setConversations((previous) => [newChat, ...previous]);
  setActiveChatId(newChat.id);
  setMessages([]);
  setQuestion("");
  setError("");
}
function openConversation(chat) {
  if (loading) return;

  setActiveChatId(chat.id);
  setMessages(chat.messages || []);
  setQuestion("");
  setError("");
}


async function deleteConversation(chatId) {
  if (loading || uploading) return;

  const chatToDelete = conversations.find(
    (chat) => chat.id === chatId
  );

  if (!chatToDelete) return;

  const confirmed = window.confirm(
    `Delete "${chatToDelete.title}" and all its documents? This cannot be undone.`
  );

  if (!confirmed) return;

  try {
    const response = await fetch(
      `http://127.0.0.1:8000/chats/${encodeURIComponent(chatId)}/documents`,
      { method: "DELETE" }
    );

    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.detail || "Chat document deletion failed.");
    }

    // Remove the conversation from browser storage.
    setConversations((previous) =>
      previous.filter((chat) => chat.id !== chatId)
    );

    // Remove its document list from browser storage.
    setDocumentsByChat((previous) => {
      const updated = { ...previous };
      delete updated[chatId];
      return updated;
    });

    if (activeChatId === chatId) {
      setActiveChatId(null);
      setMessages([]);
      setQuestion("");
      setError("");
    }
  } catch (error) {
    console.error("Chat deletion failed:", error);
    window.alert(error.message || "Could not delete this conversation.");
  }
}

  return (
    <div className={`workspace ${theme === "dark" ? "dark-mode" : ""}`}>
      
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">S</div>
          <div>
            <strong>Self-Healing RAG</strong>
            <span>AI Knowledge Workspace</span>
          </div>
        </div>

        <button className="new-chat-button" onClick={startNewChat}>
          <span>＋</span> New conversation
        </button>

        <div className="sidebar-section">
          <p className="section-label">WORKSPACE</p>
          <div className="sidebar-item active">
            <span>◈</span> Knowledge chat
          </div>
        </div>

<div className="history-panel">
  <p className="section-label">RECENT CONVERSATIONS</p>

  {conversations.length === 0 ? (
    <p className="empty-history">Your conversations will appear here.</p>
  ) : (
    <div className="history-list">
      {conversations.map((chat) => (
        <div className="history-row" key={chat.id}>
          <button
            className={`history-item ${
              activeChatId === chat.id ? "selected" : ""
            }`}
            onClick={() => openConversation(chat)}
            disabled={loading}
            title={chat.title}
            type="button"
          >
            <span className="history-icon">◷</span>
            <span className="history-title">{chat.title}</span>
          </button>
          <button
            className="delete-chat-button"
            onClick={() => deleteConversation(chat.id)}
            disabled={loading}
            type="button"
            aria-label={`Delete ${chat.title}`}
            title="Delete conversation"
          >
            ×
          </button>
        </div>
      ))}
    </div>
  )}
</div>

        <div className="sidebar-footer">
          <span className="status-dot" />
          <div>
            <strong>RAG backend</strong>
            <span>Local development</span>
          </div>
        </div>
      </aside>

      <main className="main-panel">
        <header className="topbar">
          <div>
            <span className="breadcrumb">Workspace</span>
            <span className="breadcrumb-separator">/</span>
            <strong>Knowledge chat</strong>
          </div>
          <div className="topbar-actions">
            <span className="local-badge">
              <span className="status-dot" /> Local environment
            </span>
            <button
              className="theme-toggle"
              type="button"
              onClick={() =>
                setTheme(theme === "light" ? "dark" : "light")
              }
              aria-label={theme === "light" ? "Switch to dark mode" : "Switch to light mode"}
            >
              {theme === "light" ? "🌙 Dark mode" : "☀️ Light mode"}
            </button>
          </div>
        </header>

        <div className="chat-workspace-layout">
        <div className="chat-main-column">
        <section className="chat-area">
          {messages.length === 0 ? (
            <div className="welcome">
              <div className="welcome-icon">✳</div>
              <span className="eyebrow">YOUR AI KNOWLEDGE ASSISTANT</span>
              <h1>Ask your knowledge base.</h1>
              <p>
                Explore information in your stored documents with retrieval,
                answer generation, and verification.
              </p>

              <div className="feature-grid">
                <div className="feature-card">
                  <span className="feature-icon">⌕</span>
                  <strong>Relevant retrieval</strong>
                  <p>Find useful chunks from your document collection.</p>
                </div>
                <div className="feature-card">
                  <span className="feature-icon">↻</span>
                  <strong>Self-healing search</strong>
                  <p>Retry retrieval with a rewritten query when needed.</p>
                </div>
                <div className="feature-card">
                  <span className="feature-icon">✓</span>
                  <strong>Answer verification</strong>
                  <p>Check whether an answer is supported by context.</p>
                </div>
              </div>

            </div>
          ) : (
            <div className="conversation">
              {messages.map((message) => (
                <article className="message-group" key={message.id}>
                  <div className="user-message">
                    <div className="avatar user-avatar">Y</div>
                    <div>
                      <span className="message-author">You</span>
                      <p>{message.question}</p>
                    </div>
                  </div>

                  <div className="assistant-message">
                    <div className="avatar assistant-avatar">S</div>
                    <div className="answer-content">
                      <span className="message-author">Self-Healing RAG</span>

                      {message.status === "loading" ? (
                        <p className="thinking">
                          <span className="loading-dot" />
                          Searching your knowledge base...
                        </p>
                      ) : message.status === "failed" ? (
                        <p className="inline-error">
                          This request could not reach the backend.
                        </p>
                      ) : (
                        <>
                          <p className="answer-text">{message.answer}</p>
                          <span
                            className={
                              message.verified
                                ? "verification verified"
                                : "verification unverified"
                            }
                          >
                            {message.verified
                              ? "✓ Verification passed"
                              : "⚠ No verified answer"}
                          </span>
                        </>
                      )}
                    </div>
                  </div>
                </article>
              ))}
              <div aria-live="polite" className="error-message">
                {error}
              </div>
              <div ref={messagesEndRef} />
            </div>
          )}
        </section>

        <footer className="composer-area">
          <form className="composer" onSubmit={handleAsk}>
            <textarea
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              onKeyDown={(event) => {
                if (
                  event.key === "Enter" &&
                  !event.shiftKey &&
                  !event.nativeEvent.isComposing
                ) {
                  event.preventDefault();
                  event.currentTarget.form?.requestSubmit();
                }
              }}
              placeholder="Ask a question about your documents..."
              rows={2}
              aria-label="Your question"
            />
            <div className="composer-bottom">
              <span>Enter to send · Shift + Enter for a new line</span>
              <button
                className="send-button"
                type="submit"
                disabled={loading || !question.trim()}
              >
                {loading ? "Thinking..." : "Ask question ↑"}
              </button>
            </div>
          </form>
          <p className="disclaimer">
            Answers depend on retrieved context. Verification does not
            guarantee factual correctness.
          </p>
        </footer>
        </div>

        <aside className="chat-documents-panel">
          <div className="chat-documents-heading">
            <div>
              <p className="section-label">THIS CHAT</p>
              <h2>Documents</h2>
            </div>
            <span className="document-count">{uploadedDocuments.length}</span>
          </div>
          <p className="chat-documents-description">
            Files uploaded here belong to this conversation.
          </p>
          <div className="chat-upload-controls">
            <input
              ref={fileInputRef}
              type="file"
              accept=".pdf,.txt"
              hidden
              onChange={handleFileSelection}
            />
            <button
              className="upload-button"
              type="button"
              onClick={() => fileInputRef.current?.click()}
              disabled={uploading}
            >
              Choose PDF or TXT
            </button>
            {selectedFile && <p className="selected-file">Selected: {selectedFile.name}</p>}
            <button
              className="upload-button chat-upload-submit"
              type="button"
              onClick={handleUpload}
              disabled={!selectedFile || uploading}
            >
              {uploading ? "Uploading..." : "Upload to this chat"}
            </button>
            {uploadStatus && <p className="upload-note" role="status" aria-live="polite">{uploadStatus}</p>}
          </div>
          <div className="chat-document-list">
            {uploadedDocuments.length === 0 ? (
              <p className="empty-history">No documents uploaded to this chat yet.</p>
            ) : (
              uploadedDocuments.map((document) => (
                <div className="chat-document-item" key={document.document_id}>
                  <span className="chat-document-icon">▤</span>
                  <div className="chat-document-details">
                    <button
  className="delete-chat-button"
  type="button"
  onClick={() => handleDeleteDocument(document)}
  disabled={uploading || loading}
  aria-label={`Delete ${document.file_name}`}
  title="Delete document"
>
  ×
</button>
                    <strong title={document.file_name}>{document.file_name}</strong>
                    <span>{document.chunks_stored} chunk(s) stored</span>
                  </div>
                </div>
              ))
            )}
          </div>
          <p className="upload-note">Supported formats: PDF and TXT. Stored text remains in your local ChromaDB.</p>
        </aside>
        </div>
      </main>
    </div>
  );
}

export default App;
