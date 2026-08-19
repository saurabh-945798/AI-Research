import AnswerRenderer from "./AnswerRenderer";
import SourceList from "./SourceList";
import { Globe, BookOpen } from "lucide-react";

export default function ResearchResult({ answer, usedWebSearch, sources }) {
  return (
    <div
      className="w-full max-w-3xl mx-auto px-4 sm:px-6"
      role="region"
      aria-live="polite"
    >
      <div className="rounded-xl border border-gray-800 bg-gray-900/60 p-5 sm:p-7">
        <AnswerRenderer answer={answer} />
        <SourceList sources={sources} />
      </div>

      <div className="mt-3 flex items-center gap-1.5 text-xs text-gray-600 px-1">
        {usedWebSearch ? (
          <>
            <Globe className="w-3 h-3" />
            Web research used
          </>
        ) : (
          <>
            <BookOpen className="w-3 h-3" />
            Answered from general knowledge
          </>
        )}
      </div>
    </div>
  );
}
