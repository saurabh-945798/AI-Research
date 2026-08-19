import { useState } from "react";
import { Loader2 } from "lucide-react";
import SectionEditor from "./SectionEditor";

export default function ExecutiveSummary({ content, onEdit, onRegenerate, isRegenerating }) {
  const [editing, setEditing] = useState(false);
  const [value, setValue] = useState(content);

  if (isRegenerating) {
    return (
      <div className="rounded-xl border border-gray-800 bg-gray-900/60 p-6">
        <SectionHeader title="Executive Summary" />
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
        <SectionHeader title="Executive Summary" />
        <SectionEditor
          value={value}
          onChange={setValue}
          onSave={() => { onEdit(value); setEditing(false); }}
          onCancel={() => { setValue(content); setEditing(false); }}
          multiline
        />
      </div>
    );
  }

  const paragraphs = (content || "").split("\n\n").filter((p) => p.trim());

  return (
    <div className="rounded-xl border border-gray-800 bg-gray-900/60 p-6 group">
      <div className="flex items-center justify-between mb-4">
        <SectionHeader title="Executive Summary" />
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
      <div className="space-y-3">
        {paragraphs.map((p, i) => (
          <p key={i} className="text-sm text-gray-300 leading-relaxed">
            {p}
          </p>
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
