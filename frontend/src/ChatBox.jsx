import React, { useEffect, useRef, useState } from "react";
import { Send, Bot, User } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";
import ReactMarkdown from "react-markdown";

export default function ChatBox({ onGenerateReply }) {
  const [messages, setMessages] = useState([
    { id: uid(), role: "bot", text: "Xin chào! Bạn muốn học về chủ đề gì hôm nay?", time: now() },
  ]);
  const [input, setInput] = useState("");
  const [isTyping, setIsTyping] = useState(false);
  const listRef = useRef(null);

  useEffect(() => {
    if (listRef.current) {
      listRef.current.scrollTop = listRef.current.scrollHeight;
    }
  }, [messages, isTyping]);

  const handleSend = async () => {
    const trimmed = input.trim();
    if (!trimmed) return;
    const newMsg = { id: uid(), role: "user", text: trimmed, time: now() };
    setMessages((m) => [...m, newMsg]);
    setInput("");

    setIsTyping(true);
    try {
      let replyText = "";
      if (onGenerateReply) {
        replyText = await onGenerateReply(trimmed);
      } else {
        replyText = "(Chưa kết nối backend)";
      }
      setMessages((m) => [
        ...m,
        { id: uid(), role: "bot", text: replyText, time: now() },
      ]);
    } catch (err) {
      console.error(err);
      setMessages((m) => [
        ...m,
        { id: uid(), role: "bot", text: "Đã xảy ra lỗi khi xử lý tin nhắn.", time: now() },
      ]);
    } finally {
      setIsTyping(false);
    }
  };

  const onKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="w-full h-screen flex items-center justify-center bg-neutral-100 p-4">
      <div className="w-full h-full bg-white rounded-3xl shadow-2xl ring-1 ring-black/5 overflow-hidden grid grid-rows-[auto,1fr,auto]">
        <div className="flex items-center px-5 py-3 border-b border-neutral-200/80 bg-white/60 backdrop-blur">
          <div className="flex items-center gap-3">
            <div className="relative">
              <div className="h-10 w-10 rounded-2xl bg-gradient-to-br from-indigo-500 to-violet-500 flex items-center justify-center text-white shadow">
                <Bot size={20} />
              </div>
              <span className="absolute -bottom-1 -right-1 h-3 w-3 rounded-full bg-emerald-500 ring-2 ring-white" />
            </div>
            <div>
              <div className="text-sm font-semibold text-neutral-900">Teaching Assistant</div>
              <div className="text-xs text-neutral-500">Online</div>
            </div>
          </div>
        </div>

        <div ref={listRef} className="overflow-y-auto px-4 sm:px-6 py-4 space-y-3 bg-neutral-50/60">
          {messages.map((m) => (
            <MessageBubble key={m.id} role={m.role} text={m.text} time={m.time} />
          ))}

          <AnimatePresence>
            {isTyping && (
              <motion.div
                initial={{ opacity: 0, y: 6 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: 6 }}
                className="flex items-end gap-2"
              >
                <Avatar role="bot" />
                <div className="rounded-2xl rounded-tl-sm bg-white ring-1 ring-neutral-200 px-3 py-2 text-sm text-neutral-700">
                  <TypingDots />
                </div>
                <span className="text-[10px] text-neutral-400 ml-1">typing…</span>
              </motion.div>
            )}
          </AnimatePresence>
        </div>

        <div className="px-4 sm:px-5 py-3 bg-white/80 border-t border-neutral-200/80 backdrop-blur">
          <div className="flex items-end gap-2">
            <div className="flex-1">
              <div className="rounded-2xl ring-1 ring-neutral-200 bg-white">
                <textarea
                  className="w-full resize-none bg-transparent outline-none px-4 py-3 text-sm leading-5 text-neutral-800 placeholder-neutral-400 max-h-40"
                  rows={1}
                  placeholder="Viết tin nhắn…"
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  onKeyDown={onKeyDown}
                  disabled={isTyping}
                />
                <div className="flex items-center justify-end px-2 pb-2">
                  <button
                    onClick={handleSend}
                    className={`inline-flex items-center gap-2 rounded-xl px-3 py-2 text-sm font-medium text-white ${isTyping ? 'bg-gray-400 cursor-not-allowed' : 'bg-neutral-900 hover:bg-neutral-800'}`}
                    disabled={isTyping}
                  >
                    <Send size={16} /> Gửi
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

function MessageBubble({ role = "user", text, time }) {
  const isUser = role === "user";
  return (
    <motion.div
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      className={`flex items-end gap-2 ${isUser ? "justify-end" : ""}`}
    >
      {!isUser && <Avatar role="bot" />}
      <div className={`max-w-[80%] sm:max-w-[70%] md:max-w-[65%] flex flex-col ${isUser ? "items-end" : "items-start"}`}>
        <div
          className={`px-4 py-2 text-sm leading-6 rounded-2xl ring-1 shadow-sm whitespace-pre-wrap break-words ${
            isUser
              ? "bg-neutral-900 text-white ring-black/10 rounded-br-sm"
              : "bg-white text-neutral-800 ring-neutral-200 rounded-tl-sm"
          }`}
        >
          {text}
        </div>
        <span className="mt-1 text-[10px] text-neutral-400">{time}</span>
      </div>
      {isUser && <Avatar role="user" />}
    </motion.div>
  );
}

function Avatar({ role }) {
  const isUser = role === "user";
  return (
    <div
      className={`h-8 w-8 shrink-0 rounded-xl ring-1 flex items-center justify-center shadow-sm ${
        isUser
          ? "bg-gradient-to-br from-rose-500 to-orange-500 text-white ring-black/5"
          : "bg-gradient-to-br from-indigo-500 to-violet-500 text-white ring-black/5"
      }`}
    >
      {isUser ? <User size={16} /> : <Bot size={16} />}
    </div>
  );
}

function TypingDots() {
  return (
    <div className="flex items-center gap-1">
      <Dot /> <Dot delay={0.12} /> <Dot delay={0.24} />
    </div>
  );
}

function Dot({ delay = 0 }) {
  return (
    <motion.span
      className="inline-block h-1.5 w-1.5 rounded-full bg-neutral-400"
      animate={{ y: [0, -3, 0], opacity: [0.6, 1, 0.6] }}
      transition={{ duration: 0.8, repeat: Infinity, ease: "easeInOut", delay }}
    />
  );
}

function uid() {
  return Math.random().toString(36).slice(2) + Date.now().toString(36);
}
function now() {
  const d = new Date();
  return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}
