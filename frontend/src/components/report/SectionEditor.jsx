import { useState } from "react";
import { Check, X } from "lucide-react";

export default function SectionEditor({ value, onChange, onSave, onCancel, multiline, placeholder }) {
  return (
    <div className="mt-3 space-y-3">
      {multiline ? (
        <textarea
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder={placeholder || "Enter content..."}
          rows={8}
          className="w-full resize-y rounded-lg border border-gray-700 bg-gray-950/60 px-3 py-2.5 text-sm text-gray-200 placeholder:text-gray-600 focus:outline-none focus:border-indigo-500/50 focus:ring-1 focus:ring-indigo-500/30 transition-all leading-relaxed"
        />
      ) : (
        <input
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder={placeholder || "Enter content..."}
          className="w-full rounded-lg border border-gray-700 bg-gray-950/60 px-3 py-2.5 text-sm text-gray-200 placeholder:text-gray-600 focus:outline-none focus:border-indigo-500/50 focus:ring-1 focus:ring-indigo-500/30 transition-all"
        />
      )}
      <div className="flex gap-2">
        <button
          onClick={onSave}
          className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-indigo-500 transition-colors cursor-pointer"
        >
          <Check className="w-3 h-3" />
          Save
        </button>
        <button
          onClick={onCancel}
          className="inline-flex items-center gap-1.5 rounded-lg border border-gray-700 bg-gray-900/50 px-3 py-1.5 text-xs font-medium text-gray-400 hover:text-gray-200 hover:border-gray-600 transition-colors cursor-pointer"
        >
          <X className="w-3 h-3" />
          Cancel
        </button>
      </div>
    </div>
  );
}
