import { AlertTriangle, RefreshCw } from "lucide-react";

const STATUS_MAP = {
  400: "Bad request. Please check your input and try again.",
  404: "The requested resource was not found.",
  429: "Too many requests. Please wait a moment and try again.",
  500: "The server encountered an error. Please try again later.",
  502: "The research service is temporarily unavailable.",
  503: "The service is currently unavailable. Please try again later.",
};

export default function ErrorState({ message, onRetry }) {
  const humanMessage =
    STATUS_MAP[Number(message?.match(/\((\d+)\)/)?.[1])] || message;

  return (
    <div
      className="w-full max-w-3xl mx-auto px-4 sm:px-6 py-16 flex flex-col items-center text-center"
      role="alert"
      aria-live="assertive"
    >
      <div className="w-12 h-12 rounded-2xl bg-red-500/10 border border-red-500/20 flex items-center justify-center mb-5">
        <AlertTriangle className="w-6 h-6 text-red-400" />
      </div>

      <h2 className="text-lg font-semibold text-gray-100 mb-1">
        Research couldn't be completed
      </h2>
      <p className="text-sm text-gray-500 max-w-sm mb-6 leading-relaxed">
        {humanMessage}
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
