"use client";

import { useState, useEffect } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import rehypeHighlight from "rehype-highlight";
import { GitBranch, Loader2, Send, FileText, CheckCircle2, Folder } from "lucide-react";
import "highlight.js/styles/github.css";

interface Message {
  role: "user" | "assistant";
  text: string;
  files?: string[];
}

export default function Home() {
  const [githubUrl, setGithubUrl] = useState("");
  const [selectedRepo, setSelectedRepo] = useState("");
  const [repos, setRepos] = useState<string[]>([]);
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState<Message[]>([]);
  const [loading, setLoading] = useState(false);
  const [cloning, setCloning] = useState(false);
  const [indexing, setIndexing] = useState(false);
  const [currentStatus, setCurrentStatus] = useState("");
  const [currentFile, setCurrentFile] = useState<string | null>(null);
  const [streamingAnswer, setStreamingAnswer] = useState("");

  useEffect(() => {
    fetchRepos();
  }, []);

  const fetchRepos = async () => {
    try {
      const res = await fetch("http://localhost:8000/repos");
      const data = await res.json();
      setRepos(data.repos || []);
    } catch {
      console.error("Failed to fetch repos");
    }
  };

  const cloneRepo = async () => {
    if (!githubUrl) return;

    setCloning(true);
    try {
      const res = await fetch("http://localhost:8000/clone", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ github_url: githubUrl }),
      });

      const data = await res.json();

      if (data.success) {
        setSelectedRepo(data.repo_name);
        setGithubUrl("");
        await fetchRepos();
        // Poll until the background summary generation is done
        pollIndexStatus(data.repo_name);
      } else {
        alert("Failed to clone: " + data.error);
      }
    } catch {
      alert("Error cloning repository");
    } finally {
      setCloning(false);
    }
  };

  const pollIndexStatus = async (repoName: string) => {
    setIndexing(true);
    const MAX_POLLS = 30; // 30 × 2s = 60s max wait
    for (let i = 0; i < MAX_POLLS; i++) {
      await new Promise((r) => setTimeout(r, 2000));
      try {
        const res = await fetch(`http://localhost:8000/index-status/${repoName}`);
        const data = await res.json();
        if (data.has_summary) {
          setIndexing(false);
          return;
        }
      } catch {
        // ignore, keep polling
      }
    }
    setIndexing(false); // timeout
  };

  const sendMessage = async () => {
    if (!question || !selectedRepo) return;

    const newMessages: Message[] = [...messages, { role: "user", text: question }];
    setMessages(newMessages);
    setQuestion("");
    setLoading(true);
    setCurrentStatus("Starting...");
    setCurrentFile(null);
    setStreamingAnswer("");

    try {
      const response = await fetch("http://localhost:8000/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          repo: selectedRepo,
          question: question,
        }),
      });

      const reader = response.body?.getReader();
      const decoder = new TextDecoder();

      if (!reader) {
        throw new Error("No reader available");
      }

      let buffer = "";
      
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n");
        buffer = lines.pop() || "";

        for (const line of lines) {
          if (line.startsWith("data: ")) {
            const data = JSON.parse(line.slice(6));

            if (data.type === "status") {
              setCurrentStatus(data.message);
              setCurrentFile(null);
            } else if (data.type === "reading_file") {
              setCurrentFile(data.file);
            } else if (data.type === "files_selected") {
              setCurrentStatus(`Selected ${data.files.length} files`);
            } else if (data.type === "answer_chunk") {
              setStreamingAnswer((prev) => prev + data.chunk);
            } else if (data.type === "answer_complete") {
              setMessages([
                ...newMessages,
                {
                  role: "assistant",
                  text: data.answer,
                  files: data.files_used,
                },
              ]);
              setCurrentStatus("");
              setCurrentFile(null);
              setStreamingAnswer("");
            } else if (data.type === "error") {
              setMessages([
                ...newMessages,
                {
                  role: "assistant",
                  text: `Error: ${data.message}`,
                },
              ]);
              setCurrentStatus("");
              setCurrentFile(null);
              setStreamingAnswer("");
            }
          }
        }
      }
    } catch {
      setMessages([
        ...newMessages,
        {
          role: "assistant",
          text: "Error: Failed to get response",
        },
      ]);
      setCurrentStatus("");
      setCurrentFile(null);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="h-screen flex" style={{ background: 'var(--background)', color: 'var(--foreground)' }}>
      {/* Sidebar */}
      <div className="w-72 flex flex-col border-r" style={{ background: 'var(--sidebar-bg)', borderColor: 'var(--border)' }}>
        {/* Header */}
        <div className="p-6 border-b" style={{ borderColor: 'var(--border)' }}>
          <div className="flex items-center gap-2">
            <GitBranch size={20} style={{ color: 'var(--accent)' }} />
            <h1 className="text-xl font-semibold" style={{ color: 'var(--accent)' }}>
              CodeX AI
            </h1>
          </div>
          <p className="text-sm mt-1 opacity-60">Repository Assistant</p>
        </div>

        {/* Clone Section */}
        <div className="p-4 border-b" style={{ borderColor: 'var(--border)' }}>
          <label className="text-xs font-medium opacity-60 uppercase tracking-wide mb-2 block">
            Clone Repository
          </label>
          <div className="space-y-2">
            <input
              className="w-full px-3 py-2 rounded-lg border text-sm transition-all focus:outline-none focus:ring-1"
              style={{ 
                background: 'var(--background)', 
                borderColor: 'var(--border)',
                color: 'var(--foreground)'
              }}
              placeholder="https://github.com/user/repo"
              value={githubUrl}
              onChange={(e) => setGithubUrl(e.target.value)}
              disabled={cloning}
              onKeyDown={(e) => e.key === "Enter" && cloneRepo()}
            />
            <button
              onClick={cloneRepo}
              disabled={cloning || !githubUrl}
              className="w-full px-4 py-2 rounded-lg font-medium text-sm transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
              style={{ 
                background: 'var(--accent)', 
                color: 'white'
              }}
            >
              {cloning ? (
                <>
                  <Loader2 size={16} className="animate-spin" />
                  Cloning...
                </>
              ) : (
                <>
                  <GitBranch size={16} />
                  Clone Repository
                </>
              )}
            </button>
            {indexing && (
              <div className="flex items-center gap-2 text-xs opacity-60 mt-1">
                <Loader2 size={12} className="animate-spin" style={{ color: 'var(--accent)' }} />
                Indexing &amp; analyzing repo...
              </div>
            )}
          </div>
        </div>

        {/* Repo Selector */}
        {repos.length > 0 && (
          <div className="p-4 border-b" style={{ borderColor: 'var(--border)' }}>
            <label className="text-xs font-medium opacity-60 uppercase tracking-wide mb-2 block">
              Active Repository
            </label>
            <select
              className="w-full px-3 py-2 rounded-lg border text-sm transition-all focus:outline-none focus:ring-1 cursor-pointer"
              style={{ 
                background: 'var(--background)', 
                borderColor: 'var(--border)',
                color: 'var(--foreground)'
              }}
              value={selectedRepo}
              onChange={(e) => setSelectedRepo(e.target.value)}
            >
              <option value="">Select Repository</option>
              {repos.map((repo) => (
                <option key={repo} value={repo}>
                  {repo}
                </option>
              ))}
            </select>
          </div>
        )}

        {/* Info Section */}
        <div className="flex-1 p-4 overflow-y-auto">
          <div className="text-xs opacity-60 space-y-3">
            <div className="p-3 rounded-lg border" style={{ borderColor: 'var(--border)' }}>
              <div className="font-medium mb-2 flex items-center gap-2">
                <CheckCircle2 size={14} />
                Supported Projects
              </div>
              <ul className="space-y-1">
                <li>• Web & Backend</li>
                <li>• Mobile (iOS/Android)</li>
                <li>• Blockchain & Smart Contracts</li>
                <li>• AI/ML & Data Science</li>
              </ul>
            </div>
          </div>
        </div>
      </div>

      {/* Main Chat Area */}
      <div className="flex-1 flex flex-col">
        {/* Chat Messages */}
        <div className="flex-1 overflow-y-auto">
          <div className="max-w-3xl mx-auto px-6 py-8 space-y-8">
            {messages.length === 0 && !loading && (
              <div className="h-full flex items-center justify-center">
                <div className="text-center max-w-md">
                  <div className="mb-4 flex justify-center">
                    <div 
                      className="w-16 h-16 rounded-2xl flex items-center justify-center"
                      style={{ background: 'var(--sidebar-bg)', border: '1px solid var(--border)' }}
                    >
                      <GitBranch size={32} style={{ color: 'var(--accent)' }} />
                    </div>
                  </div>
                  <h2 className="text-2xl font-semibold mb-2">
                    Welcome to CodeX AI
                  </h2>
                  <p className="opacity-60">
                    {selectedRepo
                      ? "Ask me anything about your repository"
                      : "Clone a repository to get started"}
                  </p>
                </div>
              </div>
            )}

            {messages.map((m, i) => (
              <div key={i} className="space-y-3 animate-fadeIn">
                <div className="flex items-center gap-3">
                  <div
                    className="w-7 h-7 rounded-full flex items-center justify-center text-sm font-medium"
                    style={{ 
                      background: m.role === "user" ? 'var(--accent)' : 'var(--sidebar-bg)',
                      color: m.role === "user" ? 'white' : 'var(--foreground)',
                      border: m.role === "assistant" ? '1px solid var(--border)' : 'none'
                    }}
                  >
                    {m.role === "user" ? "Y" : "AI"}
                  </div>
                  <div className="font-medium text-sm">
                    {m.role === "user" ? "You" : "CodeX AI"}
                  </div>
                </div>

                <div className="ml-10">
                  {m.role === "user" ? (
                    <div className="text-base">{m.text}</div>
                  ) : (
                    <div className="prose prose-sm max-w-none">
                      <ReactMarkdown
                        remarkPlugins={[remarkGfm]}
                        rehypePlugins={[rehypeHighlight]}
                        components={{
                          code: ({ className, children, ...props }) => {
                            const match = /language-(\w+)/.exec(className || "");
                            const isInline = !match;

                            return isInline ? (
                              <code 
                                className="px-1.5 py-0.5 rounded text-sm font-mono"
                                style={{ background: 'var(--sidebar-bg)', color: 'var(--accent)' }}
                                {...props}
                              >
                                {children}
                              </code>
                            ) : (
                              <code className={className} {...props}>
                                {children}
                              </code>
                            );
                          },
                          pre: ({ children }) => (
                            <pre className="p-4 rounded-lg overflow-x-auto border my-4" style={{ background: 'var(--sidebar-bg)', borderColor: 'var(--border)' }}>
                              {children}
                            </pre>
                          ),
                        }}
                      >
                        {m.text}
                      </ReactMarkdown>
                    </div>
                  )}

                  {m.files && m.files.length > 0 && (
                    <details className="mt-3 text-xs opacity-60 cursor-pointer">
                      <summary className="hover:opacity-80 flex items-center gap-2">
                        <Folder size={12} />
                        Referenced {m.files.length} file{m.files.length > 1 ? "s" : ""}
                      </summary>
                      <div className="mt-2 ml-4 space-y-1 font-mono">
                        {m.files.map((file, idx) => (
                          <div key={idx} className="flex items-center gap-2">
                            <FileText size={12} />
                            {file}
                          </div>
                        ))}
                      </div>
                    </details>
                  )}
                </div>
              </div>
            ))}

            {loading && (
              <div className="space-y-4 animate-fadeIn">
                {currentStatus && (
                  <div className="flex items-center gap-3 text-sm opacity-60">
                    <div className="w-1 h-1 rounded-full animate-pulse" style={{ background: 'var(--accent)' }}></div>
                    {currentStatus}
                  </div>
                )}
                
                {currentFile && (
                  <div className="flex items-center gap-3 text-sm opacity-60">
                    <FileText size={14} style={{ color: 'var(--accent)' }} />
                    Reading: <span className="font-mono">{currentFile}</span>
                  </div>
                )}
                
                {streamingAnswer && (
                  <div className="space-y-3">
                    <div className="flex items-center gap-3">
                      <div
                        className="w-7 h-7 rounded-full flex items-center justify-center text-sm font-medium border"
                        style={{ background: 'var(--sidebar-bg)', borderColor: 'var(--border)' }}
                      >
                        AI
                      </div>
                      <div className="font-medium text-sm">CodeX AI</div>
                    </div>
                    <div className="ml-10 prose prose-sm max-w-none">
                      <ReactMarkdown
                        remarkPlugins={[remarkGfm]}
                        rehypePlugins={[rehypeHighlight]}
                        components={{
                          code: ({ className, children, ...props }) => {
                            const match = /language-(\w+)/.exec(className || "");
                            const isInline = !match;

                            return isInline ? (
                              <code 
                                className="px-1.5 py-0.5 rounded text-sm font-mono"
                                style={{ background: 'var(--sidebar-bg)', color: 'var(--accent)' }}
                                {...props}
                              >
                                {children}
                              </code>
                            ) : (
                              <code className={className} {...props}>
                                {children}
                              </code>
                            );
                          },
                          pre: ({ children }) => (
                            <pre className="p-4 rounded-lg overflow-x-auto border my-4" style={{ background: 'var(--sidebar-bg)', borderColor: 'var(--border)' }}>
                              {children}
                            </pre>
                          ),
                        }}
                      >
                        {streamingAnswer}
                      </ReactMarkdown>
                      <span className="inline-block w-1.5 h-4 ml-0.5 animate-pulse" style={{ background: 'var(--accent)' }}></span>
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>
        </div>

        {/* Input Section */}
        <div className="border-t p-4" style={{ borderColor: 'var(--border)' }}>
          <div className="max-w-3xl mx-auto flex gap-3">
            <input
              className="flex-1 px-4 py-3 rounded-xl border transition-all focus:outline-none focus:ring-1"
              style={{ 
                background: 'var(--background)', 
                borderColor: 'var(--border)',
                color: 'var(--foreground)'
              }}
              placeholder={selectedRepo ? "Ask anything about the code..." : "Clone a repository first"}
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && !e.shiftKey && sendMessage()}
              disabled={!selectedRepo || loading}
            />
            <button
              onClick={sendMessage}
              disabled={!selectedRepo || !question || loading}
              className="px-6 py-3 rounded-xl font-medium transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
              style={{ 
                background: 'var(--accent)', 
                color: 'white'
              }}
            >
              {loading ? (
                <Loader2 size={18} className="animate-spin" />
              ) : (
                <>
                  <Send size={18} />
                  Send
                </>
              )}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
