import { useState } from "react";

const SLIDE_COUNT_OPTIONS = [6, 8, 10, 12, 15];

const STYLE_OPTIONS = [
  { value: "professional", label: "Professional", color: "#6366F1" },
  { value: "modern", label: "Modern", color: "#10B981" },
  { value: "academic", label: "Academic", color: "#1E40AF" },
  { value: "startup", label: "Startup", color: "#F59E0B" },
  { value: "minimal", label: "Minimal", color: "#334155" },
  { value: "dark", label: "Dark", color: "#8B5CF6" },
];

const FONT_OPTIONS = ["Inter", "Poppins", "Roboto", "Montserrat"];

const AUDIENCE_OPTIONS = [
  { value: "general", label: "General" },
  { value: "technical", label: "Technical" },
  { value: "business", label: "Business" },
  { value: "academic", label: "Academic" },
  { value: "investor", label: "Investor" },
];

const CHART_OPTIONS = [
  { value: "automatic", label: "Automatic" },
  { value: "none", label: "None" },
  { value: "1-2", label: "1-2" },
  { value: "3-5", label: "3-5" },
  { value: "as_many_as_useful", label: "All Useful" },
];

const IMAGE_OPTIONS = [
  { value: "none", label: "None" },
  { value: "low", label: "Low" },
  { value: "medium", label: "Medium" },
  { value: "high", label: "High" },
];

export default function PresentationConfiguration({ onConfirm, onBack, loading }) {
  const [step, setStep] = useState(1);
  const [config, setConfig] = useState({
    slide_count: 10,
    style: "professional",
    font: "Inter",
    accent_color: "#4F46E5",
    audience: "general",
    charts: "automatic",
    images: "low",
    include_diagrams: true,
    include_speaker_notes: true,
  });

  const update = (key, value) => setConfig((prev) => ({ ...prev, [key]: value }));

  return (
    <div className="min-h-screen bg-gray-950 text-gray-100 flex flex-col items-center justify-center px-4">
      <div className="w-full max-w-2xl">
        <div className="text-center mb-8">
          <h1 className="text-2xl font-bold text-white mb-2">Presentation Configuration</h1>
          <p className="text-gray-400 text-sm">Customize your presentation</p>
        </div>

        {step === 1 && (
          <div className="space-y-6 bg-gray-900/50 border border-gray-800 rounded-xl p-6">
            <h2 className="text-lg font-semibold text-white">Basic Settings</h2>

            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">Number of Slides</label>
              <div className="flex gap-2">
                {SLIDE_COUNT_OPTIONS.map((count) => (
                  <button
                    key={count}
                    onClick={() => update("slide_count", count)}
                    className={`w-14 py-2 rounded-lg border text-sm font-medium transition-colors ${
                      config.slide_count === count
                        ? "border-indigo-500 bg-indigo-500/10 text-indigo-300"
                        : "border-gray-800 bg-gray-900/50 text-gray-400 hover:border-gray-700"
                    }`}
                  >
                    {count}
                  </button>
                ))}
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">Style</label>
              <div className="grid grid-cols-3 gap-3">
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
                    <div className="flex items-center gap-2">
                      <div className="w-3 h-3 rounded-full" style={{ backgroundColor: opt.color }} />
                      <span className="text-sm font-medium">{opt.label}</span>
                    </div>
                  </button>
                ))}
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">Audience</label>
              <div className="flex flex-wrap gap-2">
                {AUDIENCE_OPTIONS.map((opt) => (
                  <button
                    key={opt.value}
                    onClick={() => update("audience", opt.value)}
                    className={`px-3 py-1.5 rounded-lg border text-xs transition-colors ${
                      config.audience === opt.value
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
                {loading ? "Generating..." : "Generate Presentation"}
              </button>
            </div>
          </div>
        )}

        {step === 2 && (
          <div className="space-y-6 bg-gray-900/50 border border-gray-800 rounded-xl p-6">
            <h2 className="text-lg font-semibold text-white">Advanced Options</h2>

            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">Font</label>
              <div className="flex gap-2">
                {FONT_OPTIONS.map((font) => (
                  <button
                    key={font}
                    onClick={() => update("font", font)}
                    className={`px-3 py-1.5 rounded-lg border text-xs transition-colors ${
                      config.font === font
                        ? "border-indigo-500 bg-indigo-500/10 text-indigo-300"
                        : "border-gray-800 bg-gray-900/50 text-gray-400 hover:border-gray-700"
                    }`}
                  >
                    {font}
                  </button>
                ))}
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">Accent Color</label>
              <input
                type="color"
                value={config.accent_color}
                onChange={(e) => update("accent_color", e.target.value)}
                className="w-10 h-10 rounded border border-gray-700 bg-transparent cursor-pointer"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">Charts</label>
              <div className="flex gap-2">
                {CHART_OPTIONS.map((opt) => (
                  <button
                    key={opt.value}
                    onClick={() => update("charts", opt.value)}
                    className={`px-3 py-1.5 rounded-lg border text-xs transition-colors ${
                      config.charts === opt.value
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
                    onClick={() => update("images", opt.value)}
                    className={`px-3 py-1.5 rounded-lg border text-xs transition-colors ${
                      config.images === opt.value
                        ? "border-indigo-500 bg-indigo-500/10 text-indigo-300"
                        : "border-gray-800 bg-gray-900/50 text-gray-400 hover:border-gray-700"
                    }`}
                  >
                    {opt.label}
                  </button>
                ))}
              </div>
            </div>

            <div className="space-y-3">
              <label className="flex items-center gap-3 cursor-pointer">
                <input
                  type="checkbox"
                  checked={config.include_diagrams}
                  onChange={(e) => update("include_diagrams", e.target.checked)}
                  className="w-4 h-4 rounded border-gray-600 bg-gray-800 text-indigo-500 focus:ring-indigo-500"
                />
                <span className="text-sm text-gray-300">Include Diagrams</span>
              </label>
              <label className="flex items-center gap-3 cursor-pointer">
                <input
                  type="checkbox"
                  checked={config.include_speaker_notes}
                  onChange={(e) => update("include_speaker_notes", e.target.checked)}
                  className="w-4 h-4 rounded border-gray-600 bg-gray-800 text-indigo-500 focus:ring-indigo-500"
                />
                <span className="text-sm text-gray-300">Include Speaker Notes</span>
              </label>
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
                {loading ? "Generating..." : "Generate Presentation"}
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
