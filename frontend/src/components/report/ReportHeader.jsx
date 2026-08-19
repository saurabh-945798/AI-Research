import { ArrowLeft, Brain } from "lucide-react";

export default function ReportHeader({ onBack, title, subtitle }) {
  return (
    <header className="w-full border-b border-gray-800/60 bg-gray-950/80 backdrop-blur-md sticky top-0 z-20">
      <div className="max-w-full mx-auto px-4 sm:px-6 h-14 flex items-center gap-3">
        <button
          onClick={onBack}
          className="flex items-center gap-2.5 text-gray-100 hover:text-white transition-colors cursor-pointer"
        >
          <Brain className="w-6 h-6 text-indigo-400" />
          <span className="text-lg font-semibold tracking-tight hidden sm:inline">
            AI Research Agent
          </span>
        </button>
        <span className="text-gray-700 hidden sm:inline">/</span>
        <span className="text-sm text-gray-400 font-medium truncate max-w-xs sm:max-w-md">
          {title || "Report Workspace"}
        </span>
      </div>
    </header>
  );
}
