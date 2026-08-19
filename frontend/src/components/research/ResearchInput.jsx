import { useRef, useEffect } from "react";
import { Search } from "lucide-react";

export default function ResearchInput({ topic, setTopic, onSubmit, loading, placeholder }) {
  const textareaRef = useRef(null);

  useEffect(() => {
    if (!loading && textareaRef.current) textareaRef.current.focus();
  }, [loading]);

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      onSubmit();
    }
  };

  return (
    <div className="w-full max-w-3xl mx-auto px-4 sm:px-6">
      <div className="relative">
        <textarea
          ref={textareaRef}
          value={topic}
          onChange={(e) => setTopic(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder={placeholder || "Ask anything you want to research..."}
          disabled={loading}
          rows={3}
          aria-label="Research topic"
          className="w-full resize-none rounded-xl border border-gray-800 bg-gray-900/80 px-4 py-3.5 pr-28 text-gray-100 placeholder:text-gray-600 focus:outline-none focus:border-indigo-500/50 focus:ring-1 focus:ring-indigo-500/30 transition-all text-sm leading-relaxed disabled:opacity-50"
        />
        <button
          onClick={() => onSubmit()}
          disabled={loading || !topic.trim()}
          aria-label="Submit research"
          className="absolute right-2.5 bottom-2.5 inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-500 disabled:opacity-40 disabled:cursor-not-allowed transition-colors cursor-pointer"
        >
          {loading ? (
            <>
              <span className="inline-block w-3.5 h-3.5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
              Researching...
            </>
          ) : (
            <>
              <Search className="w-3.5 h-3.5" />
              Research
            </>
          )}
        </button>
      </div>
      <p className="mt-1.5 text-xs text-gray-600 px-1">
        Press <kbd className="text-gray-500">Enter</kbd> to submit,{" "}
        <kbd className="text-gray-500">Shift + Enter</kbd> for new line
      </p>
    </div>
  );
}
