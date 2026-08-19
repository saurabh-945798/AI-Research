import { useState, useEffect } from "react";
import { FileText } from "lucide-react";

const MESSAGES = [
  "Creating your research report...",
  "Structuring report sections...",
  "Organizing key findings...",
  "Formatting analysis...",
  "Preparing report document...",
];

export default function ReportLoading({ message }) {
  const [idx, setIdx] = useState(0);

  useEffect(() => {
    const t = setInterval(() => setIdx((i) => (i + 1) % MESSAGES.length), 2800);
    return () => clearInterval(t);
  }, []);

  return (
    <div className="flex-1 flex flex-col items-center justify-center py-24">
      <div className="w-14 h-14 rounded-2xl bg-indigo-600/10 border border-indigo-500/20 flex items-center justify-center mb-6">
        <FileText className="w-7 h-7 text-indigo-400" />
      </div>
      <div className="w-8 h-8 border-2 border-indigo-500/30 border-t-indigo-400 rounded-full animate-spin mb-4" />
      <p className="text-sm text-gray-400 transition-opacity duration-300">
        {message || MESSAGES[idx]}
      </p>
    </div>
  );
}
