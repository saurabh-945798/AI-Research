import { useState } from "react";
import { ChevronLeft, ChevronRight, X, Download, StickyNote } from "lucide-react";

export default function SlidePreview({ plan, onExport, onClose, loading }) {
  const [activeSlide, setActiveSlide] = useState(0);
  const slides = plan?.slides || [];

  const prev = () => setActiveSlide((i) => Math.max(0, i - 1));
  const next = () => setActiveSlide((i) => Math.min(slides.length - 1, i + 1));

  if (!slides.length) return null;

  const current = slides[activeSlide];

  return (
    <div className="fixed inset-0 z-50 bg-black/90 flex flex-col">
      <div className="flex items-center justify-between px-4 py-3 border-b border-gray-800">
        <div className="flex items-center gap-3">
          <button onClick={onClose} className="p-1.5 rounded-lg hover:bg-gray-800 text-gray-400 hover:text-white">
            <X className="w-5 h-5" />
          </button>
          <h2 className="text-sm font-medium text-gray-300">{plan?.title || "Presentation"}</h2>
          <span className="text-xs text-gray-500">
            Slide {activeSlide + 1} of {slides.length}
          </span>
        </div>
        <button
          onClick={onExport}
          disabled={loading}
          className="flex items-center gap-2 px-4 py-2 rounded-lg bg-indigo-600 text-white text-sm font-medium hover:bg-indigo-500 disabled:opacity-40"
        >
          <Download className="w-4 h-4" />
          Export PPT
        </button>
      </div>

      <div className="flex-1 flex overflow-hidden">
        <div className="w-48 border-r border-gray-800 overflow-y-auto py-2 px-2 space-y-2 bg-gray-950">
          {slides.map((slide, i) => (
            <button
              key={i}
              onClick={() => setActiveSlide(i)}
              className={`w-full text-left p-2 rounded-lg border transition-colors ${
                i === activeSlide
                  ? "border-indigo-500 bg-indigo-500/10"
                  : "border-gray-800 bg-gray-900/50 hover:border-gray-700"
              }`}
            >
              <div className="flex items-center gap-2">
                <span className="w-5 h-5 rounded bg-gray-800 flex items-center justify-center text-xs text-gray-400">
                  {slide.slide_number}
                </span>
                <span className="text-xs text-gray-300 truncate">{slide.title}</span>
              </div>
            </button>
          ))}
        </div>

        <div className="flex-1 flex flex-col items-center justify-center p-6">
          <div className="w-full max-w-4xl aspect-video bg-gray-900 rounded-xl border border-gray-800 flex items-center justify-center relative overflow-hidden">
            <div className="absolute inset-0 bg-gradient-to-br from-gray-900 to-gray-950" />
            <div className="relative z-10 text-center p-8">
              <div className="text-xs text-indigo-400 uppercase tracking-wider mb-2">{current.layout}</div>
              <h3 className="text-2xl font-bold text-white mb-4">{current.title}</h3>
              {current.content?.length > 0 && (
                <div className="space-y-2 max-w-lg mx-auto text-left">
                  {current.content.map((item, i) => (
                    <div key={i} className="flex items-start gap-2 text-sm text-gray-300">
                      <span className="text-indigo-400 mt-0.5">•</span>
                      <span>{item}</span>
                    </div>
                  ))}
                </div>
              )}
              {current.speaker_notes && (
                <div className="mt-4 flex items-center gap-1.5 text-xs text-gray-500 justify-center">
                  <StickyNote className="w-3 h-3" />
                  Speaker notes available
                </div>
              )}
            </div>
          </div>

          <div className="flex items-center gap-4 mt-4">
            <button
              onClick={prev}
              disabled={activeSlide === 0}
              className="p-2 rounded-lg border border-gray-800 text-gray-400 hover:text-white hover:border-gray-700 disabled:opacity-30"
            >
              <ChevronLeft className="w-5 h-5" />
            </button>
            <span className="text-sm text-gray-400">{activeSlide + 1} / {slides.length}</span>
            <button
              onClick={next}
              disabled={activeSlide === slides.length - 1}
              className="p-2 rounded-lg border border-gray-800 text-gray-400 hover:text-white hover:border-gray-700 disabled:opacity-30"
            >
              <ChevronRight className="w-5 h-5" />
            </button>
          </div>
        </div>

        <div className="w-72 border-l border-gray-800 overflow-y-auto p-4 bg-gray-950">
          <h4 className="text-xs font-medium text-gray-400 uppercase tracking-wider mb-3">Slide Details</h4>
          <div className="space-y-3">
            <div>
              <span className="text-xs text-gray-500">Type</span>
              <p className="text-sm text-gray-300">{current.slide_type}</p>
            </div>
            <div>
              <span className="text-xs text-gray-500">Layout</span>
              <p className="text-sm text-gray-300">{current.layout}</p>
            </div>
            <div>
              <span className="text-xs text-gray-500">Purpose</span>
              <p className="text-sm text-gray-300">{current.purpose || "—"}</p>
            </div>
            {current.speaker_notes && (
              <div>
                <span className="text-xs text-gray-500 flex items-center gap-1">
                  <StickyNote className="w-3 h-3" /> Speaker Notes
                </span>
                <p className="text-sm text-gray-300 mt-1 whitespace-pre-wrap">{current.speaker_notes}</p>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
