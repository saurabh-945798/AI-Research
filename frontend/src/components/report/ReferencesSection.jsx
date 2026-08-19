import { ExternalLink } from "lucide-react";

function extractDomain(url) {
  try {
    return new URL(url).hostname.replace("www.", "");
  } catch {
    return url;
  }
}

export default function ReferencesSection({ references }) {
  if (!references || references.length === 0) {
    return (
      <div className="rounded-xl border border-gray-800 bg-gray-900/60 p-6">
        <h2 className="text-lg font-semibold text-gray-100 mb-4">References</h2>
        <p className="text-sm text-gray-500 italic">No references available.</p>
      </div>
    );
  }

  return (
    <div className="rounded-xl border border-gray-800 bg-gray-900/60 p-6">
      <h2 className="text-lg font-semibold text-gray-100 mb-4">References</h2>
      <div className="space-y-2">
        {references.map((ref, i) => (
          <div
            key={i}
            className="flex items-start gap-3 rounded-lg border border-gray-800 bg-gray-950/40 p-3"
          >
            <span className="text-xs font-mono text-indigo-400 shrink-0 mt-0.5">
              [{i + 1}]
            </span>
            <div className="flex-1 min-w-0">
              <p className="text-sm font-medium text-gray-200">{ref.title || "Untitled"}</p>
              {ref.url && (
                <a
                  href={ref.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1 text-xs text-gray-500 hover:text-indigo-400 transition-colors mt-0.5"
                >
                  <ExternalLink className="w-3 h-3" />
                  {extractDomain(ref.url)}
                </a>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
