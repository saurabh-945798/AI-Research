import {
  ArrowLeft, FileDown, Eye, PanelLeftClose, PanelLeftOpen, Presentation,
} from "lucide-react";

export default function ReportToolbar({
  generating, exporting, pptExporting, onPreviewPDF, onExportPDF, onExportPPT, onBack,
  sidebarOpen, onToggleSidebar,
}) {
  return (
    <div className="sticky top-0 z-10 border-b border-gray-800/60 bg-gray-950/80 backdrop-blur-md">
      <div className="max-w-full mx-auto px-4 sm:px-6 h-12 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <button
            onClick={onBack}
            className="inline-flex items-center gap-1.5 rounded-lg border border-gray-800 bg-gray-900/50 px-3 py-1.5 text-xs font-medium text-gray-400 hover:text-gray-200 hover:border-gray-700 transition-colors cursor-pointer"
          >
            <ArrowLeft className="w-3 h-3" />
            Research
          </button>
          <button
            onClick={onToggleSidebar}
            className="hidden sm:inline-flex items-center gap-1.5 rounded-lg border border-gray-800 bg-gray-900/50 px-2.5 py-1.5 text-xs text-gray-400 hover:text-gray-200 hover:border-gray-700 transition-colors cursor-pointer"
            aria-label="Toggle sidebar"
          >
            {sidebarOpen ? (
              <PanelLeftClose className="w-3.5 h-3.5" />
            ) : (
              <PanelLeftOpen className="w-3.5 h-3.5" />
            )}
          </button>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={onPreviewPDF}
            disabled={generating || exporting || pptExporting}
            className="inline-flex items-center gap-1.5 rounded-lg border border-gray-800 bg-gray-900/50 px-3 py-1.5 text-xs font-medium text-gray-400 hover:text-gray-200 hover:border-gray-700 transition-colors cursor-pointer disabled:opacity-40 disabled:cursor-not-allowed"
          >
            {generating ? (
              <span className="inline-block w-3 h-3 border-2 border-gray-500/30 border-t-gray-300 rounded-full animate-spin" />
            ) : (
              <Eye className="w-3.5 h-3.5" />
            )}
            PDF Preview
          </button>
          <button
            onClick={onExportPDF}
            disabled={generating || exporting || pptExporting}
            className="inline-flex items-center gap-1.5 rounded-lg bg-gray-800 border border-gray-700 px-3 py-1.5 text-xs font-medium text-gray-300 hover:text-white hover:border-gray-600 transition-colors cursor-pointer disabled:opacity-40 disabled:cursor-not-allowed"
          >
            {exporting ? (
              <span className="inline-block w-3 h-3 border-2 border-white/30 border-t-white rounded-full animate-spin" />
            ) : (
              <FileDown className="w-3.5 h-3.5" />
            )}
            Export PDF
          </button>
          <button
            onClick={onExportPPT}
            disabled={generating || exporting || pptExporting}
            className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-indigo-500 transition-colors cursor-pointer disabled:opacity-40 disabled:cursor-not-allowed"
          >
            {pptExporting ? (
              <span className="inline-block w-3 h-3 border-2 border-white/30 border-t-white rounded-full animate-spin" />
            ) : (
              <Presentation className="w-3.5 h-3.5" />
            )}
            Export PPT
          </button>
        </div>
      </div>
    </div>
  );
}
