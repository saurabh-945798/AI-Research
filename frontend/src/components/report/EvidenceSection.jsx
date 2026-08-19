import { useState } from "react";
import { ExternalLink, Loader2 } from "lucide-react";
import SectionEditor from "./SectionEditor";

function extractDomain(url) {
  try {
    return new URL(url).hostname.replace("www.", "");
  } catch {
    return url;
  }
}

export default function EvidenceSection({ content, sources, onEdit, onRegenerate, isRegenerating }) {
  const [editing, setEditing] = useState(false);
  const [value, setValue] = useState(content);

  if (isRegenerating) {
    return (
      <div className="rounded-xl border border-gray-800 bg-gray-900/60 p-6">
        <SectionHeader title="Evidence & Sources" />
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
        <SectionHeader title="Evidence & Sources" />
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
        <SectionHeader title="Evidence & Sources" />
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

      {paragraphs.length > 0 && (
        <div className="space-y-3 mb-5">
          {paragraphs.map((p, i) => (
            <p key={i} className="text-sm text-gray-300 leading-relaxed">{p}</p>
          ))}
        </div>
      )}

      {sources && sources.length > 0 && (
        <div className="pt-4 border-t border-gray-800/60">
          <p className="text-xs font-medium text-gray-500 uppercase tracking-wider mb-3">
            Sources Referenced
          </p>
          <div className="grid gap-2 sm:grid-cols-2">
            {sources.map((s, i) => (
              <a
                key={s.url || i}
                href={s.url}
                target="_blank"
                rel="noopener noreferrer"
                className="group/link flex items-start gap-2 rounded-lg border border-gray-800 bg-gray-950/40 p-2.5 hover:border-gray-700 transition-colors"
              >
                <span className="text-xs text-indigo-400 font-mono shrink-0 mt-0.5">[{i + 1}]</span>
                <div className="flex-1 min-w-0">
                  <p className="text-xs font-medium text-gray-300 group-hover/link:text-white truncate">
                    {s.title}
                  </p>
                  <p className="text-[10px] text-gray-600 truncate">{extractDomain(s.url)}</p>
                </div>
                <ExternalLink className="w-3 h-3 text-gray-600 group-hover/link:text-gray-400 shrink-0 mt-0.5" />
              </a>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

function SectionHeader({ title }) {
  return (
    <h2 className="text-lg font-semibold text-gray-100">{title}</h2>
  );
}
