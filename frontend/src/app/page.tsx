"use client";

import { useState, useEffect, useRef } from "react";
import {
  Bot,
  Send,
  Activity,
  CheckCircle2,
  Clock,
  AlertCircle,
  Loader2,
  MessageSquare,
  ListTodo,
  Cpu,
  Zap,
  Globe,
  Search,
} from "lucide-react";

const API = "http://localhost:8001";

type Agent = {
  id: string;
  name: string;
  description: string;
  status: string;
  agent_type: string;
  capabilities: string;
};

type Task = {
  id: number;
  agent_id: string;
  title: string;
  description: string;
  status: string;
  priority: string;
  result: string | null;
  source: string;
  created_at: string;
};

type Message = {
  id: number;
  role: string;
  content: string;
  created_at: string;
};

const agentIcons: Record<string, React.ReactNode> = {
  "web-designer": <Globe className="w-5 h-5" />,
  "business-scraper": <Search className="w-5 h-5" />,
};

const statusColors: Record<string, string> = {
  idle: "text-[#71717a]",
  working: "text-[#6366f1]",
  error: "text-[#ef4444]",
  completed: "text-[#22c55e]",
};

const statusDots: Record<string, string> = {
  idle: "bg-[#71717a]",
  working: "bg-[#6366f1] animate-pulse-dot",
  error: "bg-[#ef4444]",
  completed: "bg-[#22c55e]",
};

const taskStatusIcons: Record<string, React.ReactNode> = {
  pending: <Clock className="w-4 h-4 text-[#71717a]" />,
  in_progress: <Loader2 className="w-4 h-4 text-[#6366f1] animate-spin" />,
  completed: <CheckCircle2 className="w-4 h-4 text-[#22c55e]" />,
  failed: <AlertCircle className="w-4 h-4 text-[#ef4444]" />,
};

const priorityColors: Record<string, string> = {
  low: "border-[#71717a]/30 text-[#71717a]",
  normal: "border-[#6366f1]/30 text-[#6366f1]",
  high: "border-[#f59e0b]/30 text-[#f59e0b]",
  urgent: "border-[#ef4444]/30 text-[#ef4444]",
};

export default function Dashboard() {
  const [agents, setAgents] = useState<Agent[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [llmProvider, setLlmProvider] = useState<"ollama" | "claude">("ollama");
  const [claudeModel, setClaudeModel] = useState("claude-sonnet-4-6");
  const [togglingLlm, setTogglingLlm] = useState(false);

  const CLAUDE_MODELS = [
    { id: "claude-haiku-4-5-20251001", label: "Haiku 4.5 — fastest, cheapest" },
    { id: "claude-sonnet-4-6",         label: "Sonnet 4.6 — balanced (default)" },
    { id: "claude-opus-4-6",           label: "Opus 4.6 — smartest, most tokens" },
  ];
  const chatEndRef = useRef<HTMLDivElement>(null);

  const fetchData = async () => {
    try {
      const [agentsRes, tasksRes, messagesRes, settingsRes] = await Promise.all([
        fetch(`${API}/agents`),
        fetch(`${API}/tasks`),
        fetch(`${API}/chat/history`),
        fetch(`${API}/settings`),
      ]);
      setAgents(await agentsRes.json());
      setTasks(await tasksRes.json());
      setMessages(await messagesRes.json());
      const s = await settingsRes.json();
      setLlmProvider(s.llm_provider);
      setClaudeModel(s.claude_model);
    } catch {
      // API not running yet
    }
  };

  const toggleLlm = async () => {
    setTogglingLlm(true);
    const next = llmProvider === "ollama" ? "claude" : "ollama";
    try {
      await fetch(`${API}/settings`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ llm_provider: next }),
      });
      setLlmProvider(next);
    } catch {}
    setTogglingLlm(false);
  };

  const changeModel = async (model: string) => {
    setClaudeModel(model);
    await fetch(`${API}/settings`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ claude_model: model }),
    }).catch(() => {});
  };

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 3000);
    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const sendMessage = async () => {
    if (!input.trim() || sending) return;
    setSending(true);

    const userMsg = input;
    setInput("");
    setMessages((prev) => [
      ...prev,
      { id: Date.now(), role: "boss", content: userMsg, created_at: new Date().toISOString() },
    ]);

    try {
      const res = await fetch(`${API}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: userMsg }),
      });
      const data = await res.json();
      setMessages((prev) => [
        ...prev,
        { id: Date.now() + 1, role: "ceo", content: data.message, created_at: new Date().toISOString() },
      ]);
      fetchData();
    } catch {
      setMessages((prev) => [
        ...prev,
        { id: Date.now() + 1, role: "ceo", content: "Connection error. Is the backend running?", created_at: new Date().toISOString() },
      ]);
    }
    setSending(false);
  };

  const pendingTasks = tasks.filter((t) => t.status === "pending").length;
  const activeTasks = tasks.filter((t) => t.status === "in_progress").length;
  const completedTasks = tasks.filter((t) => t.status === "completed").length;

  return (
    <div className="min-h-screen bg-[#0a0a0f] p-4 md:p-6">
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-[#6366f1]/10 border border-[#6366f1]/20 flex items-center justify-center">
            <Cpu className="w-5 h-5 text-[#6366f1]" />
          </div>
          <div>
            <h1 className="text-xl font-semibold tracking-tight">Agent Hub</h1>
            <p className="text-xs text-[#71717a]">CEO Command Center</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={toggleLlm}
            disabled={togglingLlm}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#111118] border border-[#1e1e2a] text-xs hover:border-[#6366f1]/50 transition-colors disabled:opacity-50"
            title="Click to switch LLM"
          >
            <Cpu className="w-3.5 h-3.5 text-[#6366f1]" />
            {llmProvider === "claude" ? "Claude" : "Ollama"}
          </button>
          {llmProvider === "claude" && (
            <select
              value={claudeModel}
              onChange={(e) => changeModel(e.target.value)}
              className="px-2 py-1.5 rounded-lg bg-[#111118] border border-[#1e1e2a] text-xs text-[#e4e4e7] hover:border-[#6366f1]/50 transition-colors focus:outline-none focus:border-[#6366f1]/50 cursor-pointer"
            >
              {CLAUDE_MODELS.map((m) => (
                <option key={m.id} value={m.id}>{m.label}</option>
              ))}
            </select>
          )}
          <div className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#111118] border border-[#1e1e2a] text-xs">
            <div className="w-1.5 h-1.5 rounded-full bg-[#22c55e] animate-pulse-dot" />
            System Online
          </div>
        </div>
      </div>

      {/* Stats Row */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-6">
        <div className="bg-[#111118] border border-[#1e1e2a] rounded-xl p-4">
          <div className="flex items-center gap-2 text-[#71717a] text-xs mb-1">
            <Bot className="w-3.5 h-3.5" /> Agents
          </div>
          <p className="text-2xl font-semibold">{agents.length}</p>
        </div>
        <div className="bg-[#111118] border border-[#1e1e2a] rounded-xl p-4">
          <div className="flex items-center gap-2 text-[#71717a] text-xs mb-1">
            <Clock className="w-3.5 h-3.5" /> Pending
          </div>
          <p className="text-2xl font-semibold text-[#f59e0b]">{pendingTasks}</p>
        </div>
        <div className="bg-[#111118] border border-[#1e1e2a] rounded-xl p-4">
          <div className="flex items-center gap-2 text-[#71717a] text-xs mb-1">
            <Activity className="w-3.5 h-3.5" /> Active
          </div>
          <p className="text-2xl font-semibold text-[#6366f1]">{activeTasks}</p>
        </div>
        <div className="bg-[#111118] border border-[#1e1e2a] rounded-xl p-4">
          <div className="flex items-center gap-2 text-[#71717a] text-xs mb-1">
            <CheckCircle2 className="w-3.5 h-3.5" /> Done
          </div>
          <p className="text-2xl font-semibold text-[#22c55e]">{completedTasks}</p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        {/* Agents Panel */}
        <div className="bg-[#111118] border border-[#1e1e2a] rounded-xl overflow-hidden">
          <div className="px-4 py-3 border-b border-[#1e1e2a] flex items-center gap-2">
            <Bot className="w-4 h-4 text-[#6366f1]" />
            <h2 className="text-sm font-medium">Agents</h2>
          </div>
          <div className="p-3 space-y-2">
            {agents.map((agent) => (
              <div
                key={agent.id}
                className="p-3 rounded-lg bg-[#0a0a0f] border border-[#1e1e2a] hover:border-[#6366f1]/30 transition-colors"
              >
                <div className="flex items-center justify-between mb-2">
                  <div className="flex items-center gap-2">
                    <div className="w-8 h-8 rounded-lg bg-[#6366f1]/10 flex items-center justify-center text-[#6366f1]">
                      {agentIcons[agent.id] || <Zap className="w-4 h-4" />}
                    </div>
                    <div>
                      <p className="text-sm font-medium">{agent.name}</p>
                      <p className="text-xs text-[#71717a]">{agent.agent_type}</p>
                    </div>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <div className={`w-2 h-2 rounded-full ${statusDots[agent.status] || statusDots.idle}`} />
                    <span className={`text-xs capitalize ${statusColors[agent.status] || statusColors.idle}`}>
                      {agent.status}
                    </span>
                  </div>
                </div>
                <p className="text-xs text-[#71717a] line-clamp-2">{agent.description}</p>
              </div>
            ))}
            {agents.length === 0 && (
              <p className="text-xs text-[#71717a] text-center py-8">No agents registered. Start the backend.</p>
            )}
          </div>
        </div>

        {/* Chat with CEO */}
        <div className="bg-[#111118] border border-[#1e1e2a] rounded-xl overflow-hidden flex flex-col h-[500px] lg:h-[600px]">
          <div className="px-4 py-3 border-b border-[#1e1e2a] flex items-center gap-2">
            <MessageSquare className="w-4 h-4 text-[#6366f1]" />
            <h2 className="text-sm font-medium">CEO Agent</h2>
            <span className="ml-auto text-xs text-[#71717a]">Talk to your CEO</span>
          </div>
          <div className="flex-1 overflow-y-auto p-3 space-y-3">
            {messages.length === 0 && (
              <div className="flex flex-col items-center justify-center h-full text-center">
                <div className="w-12 h-12 rounded-2xl bg-[#6366f1]/10 border border-[#6366f1]/20 flex items-center justify-center mb-3">
                  <Bot className="w-6 h-6 text-[#6366f1]" />
                </div>
                <p className="text-sm text-[#71717a] mb-1">CEO Agent ready</p>
                <p className="text-xs text-[#71717a]/60">Tell me what you need done.</p>
              </div>
            )}
            {messages.map((msg) => (
              <div key={msg.id} className={`flex ${msg.role === "boss" ? "justify-end" : "justify-start"}`}>
                <div
                  className={`max-w-[85%] px-3 py-2 rounded-xl text-sm ${
                    msg.role === "boss"
                      ? "bg-[#6366f1] text-white rounded-br-sm"
                      : "bg-[#1e1e2a] text-[#e4e4e7] rounded-bl-sm"
                  }`}
                >
                  {msg.content}
                </div>
              </div>
            ))}
            <div ref={chatEndRef} />
          </div>
          <div className="p-3 border-t border-[#1e1e2a]">
            <div className="flex gap-2">
              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && sendMessage()}
                placeholder="Tell the CEO what to do..."
                className="flex-1 bg-[#0a0a0f] border border-[#1e1e2a] rounded-lg px-3 py-2 text-sm placeholder-[#71717a]/50 focus:outline-none focus:border-[#6366f1]/50 transition-colors"
              />
              <button
                onClick={sendMessage}
                disabled={sending || !input.trim()}
                className="px-3 py-2 bg-[#6366f1] hover:bg-[#818cf8] disabled:opacity-30 rounded-lg transition-colors"
              >
                {sending ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
              </button>
            </div>
          </div>
        </div>

        {/* Tasks Panel */}
        <div className="bg-[#111118] border border-[#1e1e2a] rounded-xl overflow-hidden">
          <div className="px-4 py-3 border-b border-[#1e1e2a] flex items-center gap-2">
            <ListTodo className="w-4 h-4 text-[#6366f1]" />
            <h2 className="text-sm font-medium">Tasks</h2>
            <span className="ml-auto text-xs text-[#71717a]">{tasks.length} total</span>
          </div>
          <div className="p-3 space-y-2 max-h-[540px] overflow-y-auto">
            {tasks.map((task) => (
              <div
                key={task.id}
                className="p-3 rounded-lg bg-[#0a0a0f] border border-[#1e1e2a] hover:border-[#6366f1]/30 transition-colors"
              >
                <div className="flex items-start gap-2 mb-1.5">
                  {taskStatusIcons[task.status] || taskStatusIcons.pending}
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium truncate">{task.title}</p>
                    <p className="text-xs text-[#71717a] truncate">{task.description}</p>
                  </div>
                </div>
                <div className="flex items-center gap-2 mt-2">
                  <span className={`text-xs px-1.5 py-0.5 rounded border ${priorityColors[task.priority] || priorityColors.normal}`}>
                    {task.priority}
                  </span>
                  <span className="text-xs text-[#71717a]">{task.agent_id}</span>
                  <span className="text-xs text-[#71717a] ml-auto">
                    {task.source}
                  </span>
                </div>
              </div>
            ))}
            {tasks.length === 0 && (
              <p className="text-xs text-[#71717a] text-center py-8">No tasks yet. Chat with the CEO to create some.</p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
