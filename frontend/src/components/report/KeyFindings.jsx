import { useState } from "react";
import { Loader2 } from "lucide-react";
import SectionEditor from "./SectionEditor";

export default function KeyFindings({ findings, onEdit, onRegenerate, isRegenerating }) {
  const [editing, setEditing] = useState(false);
  const [value, setValue] = useState((findings || []).join("\n"));

  if (isRegenerating) {
    return (
      <div className="rounded-xl border border-gray-800 bg-gray-900/60 p-6">
        <SectionHeader title="Key Findings" />
        <div className="flex items-center gap-3 py-8 text-gray-400">
          <Loader2 className="w-4 h-4 animate-spin" />
          <span className="text-sm">Regenerating section...</span>
        </div>
      </div>
    );
  }

  if (editing) {
    return (
      <div className="rounded-xl border border-gray-800 bg-gray-900/60 p-6">
        <SectionHeader title="Key Findings" />
        <SectionEditor
          value={value}
          onChange={setValue}
          onSave={() => { onEdit(value); setEditing(false); }}
          onCancel={() => { setValue((findings || []).join("\n")); setEditing(false); }}
          multiline
          placeholder="One finding per line"
        />
      </div>
    );
  }

  return (
    <div className="rounded-xl border border-gray-800 bg-gray-900/60 p-6 group">
      <div className="flex items-center justify-between mb-4">
        <SectionHeader title="Key Findings" />
        <div className="flex gap-1.5 opacity-0 group-hover:opacity-100 transition-opacity">
          <button
            onClick={() => setEditing(true)}
            className="text-xs px-2.5 py-1 rounded-md border border-gray-700 text-gray-400 hover:text-gray-200 hover:border-gray-600 transition-colors cursor-pointer"
          >
            Edit
          </button>
          <button
            onClick={onRegenerate}
            className="text-xs px-2.5 py-1 rounded-md border border-gray-700 text-gray-400 hover:text-gray-200 hover:border-gray-600 transition-colors cursor-pointer"
          >
            Regenerate
          </button>
        </div>
      </div>
      <div className="grid gap-3 sm:grid-cols-2">
        {(findings || []).map((finding, i) => (
          <div
            key={i}
            className="flex items-start gap-3 rounded-lg border border-gray-800 bg-gray-950/40 p-3"
          >
            <span className="text-lg font-bold text-indigo-400 shrink-0 leading-none mt-0.5">
              {String(i + 1).padStart(2, "0")}
            </span>
            <p className="text-sm text-gray-300 leading-relaxed">{finding}</p>
          </div>
        ))}
      </div>
    </div>
  );
}

function SectionHeader({ title }) {
  return (
    <h2 className="text-lg font-semibold text-gray-100">{title}</h2>
  );
}
