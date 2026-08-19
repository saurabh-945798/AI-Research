import { useState } from "react";

const LENGTH_OPTIONS = [
  { value: "short", label: "Short", desc: "Concise summary with key points" },
  { value: "medium", label: "Medium", desc: "Balanced analysis with visuals" },
  { value: "detailed", label: "Detailed", desc: "In-depth analysis with methodology" },
];

const STYLE_OPTIONS = [
  { value: "professional", label: "Professional" },
  { value: "academic", label: "Academic" },
  { value: "business", label: "Business" },
  { value: "minimal", label: "Minimal" },
];

const CHART_OPTIONS = [
  { value: "automatic", label: "Automatic" },
  { value: "none", label: "None" },
  { value: "1-2", label: "1-2 Charts" },
  { value: "3-5", label: "3-5 Charts" },
  { value: "as_many_as_useful", label: "As Many as Useful" },
];

const IMAGE_OPTIONS = [
  { value: "none", label: "None" },
  { value: "low", label: "Low" },
  { value: "medium", label: "Medium" },
  { value: "high", label: "High" },
];

export default function ReportConfiguration({ onConfirm, onBack, loading }) {
  const [step, setStep] = useState(1);
  const [config, setConfig] = useState({
    length: "medium",
    style: "professional",
    chart_preference: "automatic",
    image_preference: "low",
    visual_preferences: {
      include_charts: true,
      include_images: true,
      include_methodology: false,
      include_research_confidence: false,
      include_references: true,
    },
  });

  const update = (key, value) => setConfig((prev) => ({ ...prev, [key]: value }));
  const updateVisual = (key, value) =>
    setConfig((prev) => ({ ...prev, visual_preferences: { ...prev.visual_preferences, [key]: value } }));

  return (
    <div className="min-h-screen bg-gray-950 text-gray-100 flex flex-col items-center justify-center px-4">
      <div className="w-full max-w-2xl">
        <div className="text-center mb-8">
          <h1 className="text-2xl font-bold text-white mb-2">Report Configuration</h1>
          <p className="text-gray-400 text-sm">Customize your research report</p>
        </div>

        {step === 1 && (
          <div className="space-y-6 bg-gray-900/50 border border-gray-800 rounded-xl p-6">
            <h2 className="text-lg font-semibold text-white">Basic Settings</h2>

            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">Report Length</label>
              <div className="grid grid-cols-3 gap-3">
                {LENGTH_OPTIONS.map((opt) => (
                  <button
                    key={opt.value}
                    onClick={() => update("length", opt.value)}
                    className={`p-3 rounded-lg border text-left transition-colors ${
                      config.length === opt.value
                        ? "border-indigo-500 bg-indigo-500/10 text-indigo-300"
                        : "border-gray-800 bg-gray-900/50 text-gray-400 hover:border-gray-700"
                    }`}
                  >
                    <div className="text-sm font-medium">{opt.label}</div>
                    <div className="text-xs text-gray-500 mt-1">{opt.desc}</div>
                  </button>
                ))}
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">Style</label>
              <div className="grid grid-cols-2 gap-3">
                {STYLE_OPTIONS.map((opt) => (
                  <button
                    key={opt.value}
                    onClick={() => update("style", opt.value)}
                    className={`p-3 rounded-lg border text-left transition-colors ${
                      config.style === opt.value
                        ? "border-indigo-500 bg-indigo-500/10 text-indigo-300"
                        : "border-gray-800 bg-gray-900/50 text-gray-400 hover:border-gray-700"
                    }`}
                  >
                    <div className="text-sm font-medium">{opt.label}</div>
                  </button>
                ))}
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">Charts</label>
              <div className="flex flex-wrap gap-2">
                {CHART_OPTIONS.map((opt) => (
                  <button
                    key={opt.value}
                    onClick={() => update("chart_preference", opt.value)}
                    className={`px-3 py-1.5 rounded-lg border text-xs transition-colors ${
                      config.chart_preference === opt.value
                        ? "border-indigo-500 bg-indigo-500/10 text-indigo-300"
                        : "border-gray-800 bg-gray-900/50 text-gray-400 hover:border-gray-700"
                    }`}
                  >
                    {opt.label}
                  </button>
                ))}
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">Images</label>
              <div className="flex gap-2">
                {IMAGE_OPTIONS.map((opt) => (
                  <button
                    key={opt.value}
                    onClick={() => update("image_preference", opt.value)}
                    className={`px-3 py-1.5 rounded-lg border text-xs transition-colors ${
                      config.image_preference === opt.value
                        ? "border-indigo-500 bg-indigo-500/10 text-indigo-300"
                        : "border-gray-800 bg-gray-900/50 text-gray-400 hover:border-gray-700"
                    }`}
                  >
                    {opt.label}
                  </button>
                ))}
              </div>
            </div>

            <div className="flex gap-3 justify-end pt-2">
              <button onClick={onBack} className="px-4 py-2 rounded-lg border border-gray-800 text-gray-400 text-sm hover:border-gray-700">
                Back
              </button>
              <button onClick={() => setStep(2)} className="px-4 py-2 rounded-lg bg-gray-800 text-gray-300 text-sm hover:bg-gray-700">
                Advanced Options
              </button>
              <button
                onClick={() => onConfirm(config)}
                disabled={loading}
                className="px-4 py-2 rounded-lg bg-indigo-600 text-white text-sm font-medium hover:bg-indigo-500 disabled:opacity-40"
              >
                {loading ? "Generating..." : "Generate Report"}
              </button>
            </div>
          </div>
        )}

        {step === 2 && (
          <div className="space-y-6 bg-gray-900/50 border border-gray-800 rounded-xl p-6">
            <h2 className="text-lg font-semibold text-white">Visual Options</h2>

            <div className="space-y-3">
              {[
                { key: "include_charts", label: "Include Charts" },
                { key: "include_images", label: "Include Images" },
                { key: "include_methodology", label: "Include Methodology" },
                { key: "include_research_confidence", label: "Include Research Confidence" },
                { key: "include_references", label: "Include References" },
              ].map(({ key, label }) => (
                <label key={key} className="flex items-center gap-3 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={config.visual_preferences[key]}
                    onChange={(e) => updateVisual(key, e.target.checked)}
                    className="w-4 h-4 rounded border-gray-600 bg-gray-800 text-indigo-500 focus:ring-indigo-500"
                  />
                  <span className="text-sm text-gray-300">{label}</span>
                </label>
              ))}
            </div>

            <div className="flex gap-3 justify-end pt-2">
              <button onClick={() => setStep(1)} className="px-4 py-2 rounded-lg border border-gray-800 text-gray-400 text-sm hover:border-gray-700">
                Back
              </button>
              <button
                onClick={() => onConfirm(config)}
                disabled={loading}
                className="px-4 py-2 rounded-lg bg-indigo-600 text-white text-sm font-medium hover:bg-indigo-500 disabled:opacity-40"
              >
                {loading ? "Generating..." : "Generate Report"}
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
