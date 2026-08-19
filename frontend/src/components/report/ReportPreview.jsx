import { X, FileDown, Loader2 } from "lucide-react";

export default function ReportPreview({ url, onClose }) {
  return (
    <div className="fixed inset-0 z-50 bg-black/80 flex flex-col">
      <div className="flex items-center justify-between px-4 py-3 bg-gray-900 border-b border-gray-800">
        <span className="text-sm font-medium text-gray-200">PDF Preview</span>
        <button
          onClick={onClose}
          className="inline-flex items-center gap-1.5 rounded-lg border border-gray-700 bg-gray-800 px-3 py-1.5 text-xs text-gray-300 hover:text-white hover:border-gray-600 transition-colors cursor-pointer"
        >
          <X className="w-3.5 h-3.5" />
          Close
        </button>
      </div>
      <div className="flex-1 overflow-hidden">
        <iframe
          src={url}
          title="PDF Preview"
          className="w-full h-full border-0"
        />
      </div>
    </div>
  );
}
