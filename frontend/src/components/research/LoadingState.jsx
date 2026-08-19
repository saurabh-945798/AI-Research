import { useState, useEffect } from "react";
import { Bot } from "lucide-react";

const MESSAGES = [
  "Thinking...",
  "Searching sources...",
  "Analyzing evidence...",
  "Preparing answer...",
];

export default function LoadingState() {
  const [idx, setIdx] = useState(0);

  useEffect(() => {
    const t = setInterval(() => setIdx((i) => (i + 1) % MESSAGES.length), 2600);
    return () => clearInterval(t);
  }, []);

  return (
    <div className="flex gap-3">
      <div className="w-8 h-8 rounded-full bg-indigo-600/20 border border-indigo-500/30 flex items-center justify-center shrink-0 mt-1">
        <Bot className="w-4 h-4 text-indigo-400" />
      </div>
      <div className="rounded-xl border border-gray-800 bg-gray-900/60 px-4 py-3 flex items-center gap-3">
        <span className="inline-block w-4 h-4 border-2 border-indigo-500/30 border-t-indigo-400 rounded-full animate-spin" />
        <span className="text-sm text-gray-400 transition-opacity duration-300">
          {MESSAGES[idx]}
        </span>
      </div>
    </div>
  );
}
