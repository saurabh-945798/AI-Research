import { ChevronRight, BarChart3, StickyNote } from "lucide-react";

export default function PresentationPlanPreview({ plan, onConfirm, onBack, loading }) {
  if (!plan) return null;

  return (
    <div className="min-h-screen bg-gray-950 text-gray-100 flex flex-col items-center justify-center px-4">
      <div className="w-full max-w-2xl">
        <div className="text-center mb-8">
          <h1 className="text-2xl font-bold text-white mb-2">Presentation Plan</h1>
          <p className="text-gray-400 text-sm">Review the AI-generated slide structure</p>
        </div>

        <div className="space-y-4">
          <div className="bg-gray-900/50 border border-gray-800 rounded-xl p-5">
            <h2 className="text-lg font-semibold text-white mb-1">{plan.title}</h2>
            {plan.subtitle && <p className="text-sm text-gray-400">{plan.subtitle}</p>}
            <div className="flex gap-4 mt-3 text-xs text-gray-500">
              <span>Theme: {plan.theme}</span>
              <span>Audience: {plan.audience}</span>
              <span>Slides: {plan.slides?.length || 0}</span>
            </div>
          </div>

          <div className="bg-gray-900/50 border border-gray-800 rounded-xl p-5">
            <h3 className="text-sm font-medium text-gray-300 mb-3">Slides</h3>
            <div className="space-y-2">
              {plan.slides?.map((slide, i) => (
                <div key={i} className="flex items-start gap-3 p-3 rounded-lg bg-gray-800/30">
                  <div className="w-7 h-7 rounded bg-indigo-500/10 flex items-center justify-center text-xs font-medium text-indigo-400 shrink-0">
                    {slide.slide_number}
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="text-sm font-medium text-white">{slide.title}</span>
                      <span className="text-xs text-gray-500">({slide.layout})</span>
                    </div>
                    <p className="text-xs text-gray-500 mt-1">{slide.purpose}</p>
                    {slide.speaker_notes && (
                      <div className="flex items-center gap-1 mt-1.5 text-xs text-gray-600">
                        <StickyNote className="w-3 h-3" />
                        Has speaker notes
                      </div>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="flex gap-3 justify-end pt-2">
            <button onClick={onBack} className="px-4 py-2 rounded-lg border border-gray-800 text-gray-400 text-sm hover:border-gray-700">
              Back to Config
            </button>
            <button
              onClick={onConfirm}
              disabled={loading}
              className="px-4 py-2 rounded-lg bg-indigo-600 text-white text-sm font-medium hover:bg-indigo-500 disabled:opacity-40"
            >
              {loading ? "Generating..." : "Generate Presentation"}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
