import ChatBox from "./ChatBox";

async function onGenerateReply(text) {
  const res = await fetch("http://localhost:8000/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message: text }),
  });
  if (!res.ok) throw new Error("Backend error");
  const data = await res.json(); 
  return data.reply; 
}

export default function App() {
  return <ChatBox onGenerateReply={onGenerateReply} />;
}