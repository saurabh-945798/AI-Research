import { AlertTriangle, RefreshCw } from "lucide-react";

export default function ReportError({ message, onRetry }) {
  return (
    <div className="flex-1 flex flex-col items-center justify-center py-24" role="alert">
      <div className="w-12 h-12 rounded-2xl bg-red-500/10 border border-red-500/20 flex items-center justify-center mb-5">
        <AlertTriangle className="w-6 h-6 text-red-400" />
      </div>
      <h2 className="text-lg font-semibold text-gray-100 mb-1">
        Report generation failed
      </h2>
      <p className="text-sm text-gray-500 max-w-sm mb-6 text-center leading-relaxed">
        {message || "An unexpected error occurred. Please try again."}
      </p>
      {onRetry && (
        <button
          onClick={onRetry}
          className="inline-flex items-center gap-2 rounded-lg bg-gray-800 border border-gray-700 px-4 py-2 text-sm font-medium text-gray-300 hover:text-white hover:border-gray-600 transition-colors cursor-pointer"
        >
          <RefreshCw className="w-3.5 h-3.5" />
          Try again
        </button>
      )}
    </div>
  );
}
