import { Brain, Plus } from "lucide-react";

export default function ResearchHeader({ onReset, hasSubmitted }) {
  return (
    <header className="w-full border-b border-gray-800/60 bg-gray-950/80 backdrop-blur-md sticky top-0 z-20">
      <div className="max-w-3xl mx-auto px-4 sm:px-6 h-14 flex items-center justify-between">
        <button
          onClick={onReset}
          className="flex items-center gap-2.5 text-gray-100 hover:text-white transition-colors cursor-pointer"
        >
          <Brain className="w-6 h-6 text-indigo-400" />
          <span className="text-lg font-semibold tracking-tight hidden sm:inline">
            AI Research Agent
          </span>
        </button>
        <div className="flex items-center gap-3">
          {hasSubmitted && (
            <button
              onClick={onReset}
              className="inline-flex items-center gap-1.5 rounded-lg border border-gray-800 bg-gray-900/50 px-3 py-1.5 text-xs font-medium text-gray-400 hover:text-gray-200 hover:border-gray-700 transition-colors cursor-pointer"
            >
              <Plus className="w-3 h-3" />
              New Research
            </button>
          )}
          <span className="text-xs text-gray-600">v1.0</span>
        </div>
      </div>
    </header>
  );
}
