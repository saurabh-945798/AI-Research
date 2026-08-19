import { ChevronRight, BarChart3, Image, FileText } from "lucide-react";

export default function ReportPlanPreview({ plan, onConfirm, onBack, loading }) {
  if (!plan) return null;

  return (
    <div className="min-h-screen bg-gray-950 text-gray-100 flex flex-col items-center justify-center px-4">
      <div className="w-full max-w-2xl">
        <div className="text-center mb-8">
          <h1 className="text-2xl font-bold text-white mb-2">Report Plan</h1>
          <p className="text-gray-400 text-sm">Review the AI-generated report structure</p>
        </div>

        <div className="space-y-4">
          <div className="bg-gray-900/50 border border-gray-800 rounded-xl p-5">
            <h2 className="text-lg font-semibold text-white mb-1">{plan.title}</h2>
            {plan.subtitle && <p className="text-sm text-gray-400">{plan.subtitle}</p>}
            <div className="flex gap-4 mt-3 text-xs text-gray-500">
              <span>Style: {plan.style}</span>
              <span>Length: {plan.length}</span>
              <span>Sections: {plan.sections?.length || 0}</span>
            </div>
          </div>

          <div className="bg-gray-900/50 border border-gray-800 rounded-xl p-5">
            <h3 className="text-sm font-medium text-gray-300 mb-3">Sections</h3>
            <div className="space-y-2">
              {plan.sections?.map((section, i) => (
                <div key={i} className="flex items-start gap-3 p-3 rounded-lg bg-gray-800/30">
                  <ChevronRight className="w-4 h-4 text-indigo-400 mt-0.5 shrink-0" />
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="text-sm font-medium text-white">{section.title}</span>
                      <span className="text-xs text-gray-500">({section.section_type})</span>
                      {section.priority <= 3 && (
                        <span className="text-xs px-1.5 py-0.5 rounded bg-indigo-500/10 text-indigo-400">high</span>
                      )}
                    </div>
                    <p className="text-xs text-gray-500 mt-1">{section.purpose}</p>
                    {section.visual_requirements?.length > 0 && (
                      <div className="flex gap-2 mt-1.5">
                        {section.visual_requirements.map((vr, j) => (
                          <span key={j} className="text-xs px-1.5 py-0.5 rounded bg-gray-800 text-gray-400">{vr}</span>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>

          {plan.chart_plan?.length > 0 && (
            <div className="bg-gray-900/50 border border-gray-800 rounded-xl p-5">
              <h3 className="text-sm font-medium text-gray-300 mb-3 flex items-center gap-2">
                <BarChart3 className="w-4 h-4" /> Charts ({plan.chart_plan.length})
              </h3>
              <div className="space-y-2">
                {plan.chart_plan.map((chart, i) => (
                  <div key={i} className="p-3 rounded-lg bg-gray-800/30">
                    <div className="text-sm text-white">{chart.title}</div>
                    <div className="text-xs text-gray-500 mt-1">Type: {chart.chart_type}</div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {plan.image_plan?.length > 0 && (
            <div className="bg-gray-900/50 border border-gray-800 rounded-xl p-5">
              <h3 className="text-sm font-medium text-gray-300 mb-3 flex items-center gap-2">
                <Image className="w-4 h-4" /> Images ({plan.image_plan.length})
              </h3>
              <div className="space-y-2">
                {plan.image_plan.map((img, i) => (
                  <div key={i} className="p-3 rounded-lg bg-gray-800/30 text-sm text-gray-400">
                    {img.query}
                  </div>
                ))}
              </div>
            </div>
          )}

          <div className="flex gap-3 justify-end pt-2">
            <button onClick={onBack} className="px-4 py-2 rounded-lg border border-gray-800 text-gray-400 text-sm hover:border-gray-700">
              Back to Config
            </button>
            <button
              onClick={onConfirm}
              disabled={loading}
              className="px-4 py-2 rounded-lg bg-indigo-600 text-white text-sm font-medium hover:bg-indigo-500 disabled:opacity-40"
            >
              {loading ? "Generating..." : "Generate Report"}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
