import { Search, Zap } from "lucide-react";

const EXAMPLES = [
  "What are the latest developments in AI agents?",
  "Explain JavaScript closures with examples.",
  "Compare React and Vue for large applications.",
];

export default function EmptyState({ onSelectExample }) {
  return (
    <div className="w-full max-w-3xl mx-auto px-4 sm:px-6 py-16 sm:py-24 flex flex-col items-center text-center">
      <div className="w-14 h-14 rounded-2xl bg-indigo-600/10 border border-indigo-500/20 flex items-center justify-center mb-6">
        <Search className="w-7 h-7 text-indigo-400" />
      </div>

      <h2 className="text-xl sm:text-2xl font-semibold text-gray-100 mb-2">
        Start your research
      </h2>
      <p className="text-sm text-gray-500 max-w-md mb-10 leading-relaxed">
        Ask a question and the research agent will search relevant sources,
        analyze evidence, and synthesize an answer.
      </p>

      <div className="w-full max-w-md space-y-2">
        <p className="text-xs text-gray-600 mb-3">Try an example</p>
        {EXAMPLES.map((ex) => (
          <button
            key={ex}
            onClick={() => onSelectExample(ex)}
            className="w-full text-left rounded-lg border border-gray-800 bg-gray-900/40 px-4 py-3 text-sm text-gray-400 hover:text-gray-200 hover:border-gray-700 hover:bg-gray-900 transition-colors cursor-pointer"
          >
            <span className="inline-flex items-center gap-2">
              <Zap className="w-3.5 h-3.5 text-indigo-500/60 shrink-0" />
              {ex}
            </span>
          </button>
        ))}
      </div>
    </div>
  );
}
