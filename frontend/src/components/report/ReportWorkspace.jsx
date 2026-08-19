import { useState, useEffect, useRef, useCallback } from "react";
import {
  FileText, Download, Eye, ArrowLeft, Loader2, AlertTriangle, ChevronDown,
} from "lucide-react";
import useReport from "../../hooks/useReport";
import ReportToolbar from "./ReportToolbar";
import ReportSidebar from "./ReportSidebar";
import ReportPreview from "./ReportPreview";
import ReportLoading from "./ReportLoading";
import ReportHeader from "./ReportHeader";
import ReportError from "./ReportError";
import ReportConfiguration from "./ReportConfiguration";
import ExecutiveSummary from "./ExecutiveSummary";
import KeyFindings from "./KeyFindings";
import AnalysisSection from "./AnalysisSection";
import EvidenceSection from "./EvidenceSection";
import ConclusionSection from "./ConclusionSection";
import ReferencesSection from "./ReferencesSection";

const SECTIONS = [
  { id: "overview", label: "Overview", icon: FileText },
  { id: "executive_summary", label: "Summary", icon: FileText },
  { id: "key_findings", label: "Findings", icon: FileText },
  { id: "detailed_analysis", label: "Analysis", icon: FileText },
  { id: "evidence", label: "Evidence", icon: FileText },
  { id: "conclusion", label: "Conclusion", icon: FileText },
  { id: "references", label: "References", icon: FileText },
];

export default function ReportWorkspace({ researchData, onBack }) {
  const {
    report, loading, generating, exporting, pptExporting, pdfPreview, regeneratingSection,
    error, startGeneration, updateSection, updateTitle, updateSubtitle,
    regenerate, generatePDFPreview, downloadPDF, downloadPPT, closePdfPreview, resetReport,
  } = useReport();

  const [showConfig, setShowConfig] = useState(true);
  const [activeSection, setActiveSection] = useState("overview");
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  const previewRef = useRef(null);
  const sectionRefs = useRef({});

  const handleConfigConfirm = useCallback((config) => {
    setShowConfig(false);
    startGeneration(
      researchData.topic,
      researchData.answer,
      researchData.sources,
      researchData.conversationHistory,
    );
  }, [researchData, startGeneration]);

  const scrollToSection = useCallback((sectionId) => {
    const el = sectionRefs.current[sectionId];
    if (el) {
      el.scrollIntoView({ behavior: "smooth", block: "start" });
      setActiveSection(sectionId);
    }
  }, []);

  useEffect(() => {
    if (!report) return;
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            setActiveSection(entry.target.dataset.section);
          }
        });
      },
      { rootMargin: "-20% 0px -60% 0px", threshold: 0 },
    );

    Object.values(sectionRefs.current).forEach((el) => {
      if (el) observer.observe(el);
    });

    return () => observer.disconnect();
  }, [report]);

  const handleBack = () => {
    if (pdfPreview) closePdfPreview();
    resetReport();
    onBack();
  };

  const handleExport = async () => {
    await downloadPDF();
  };

  const handlePreviewPDF = async () => {
    await generatePDFPreview();
  };

  if (showConfig && researchData && !report && !loading) {
    return (
      <ReportConfiguration
        onConfirm={handleConfigConfirm}
        onBack={handleBack}
        loading={loading}
      />
    );
  }

  if (loading && !report) {
    return (
      <div className="min-h-screen bg-gray-950 text-gray-100 flex flex-col">
        <ReportHeader onBack={handleBack} />
        <ReportLoading message="Creating your research report..." />
      </div>
    );
  }

  if (error && !report) {
    return (
      <div className="min-h-screen bg-gray-950 text-gray-100 flex flex-col">
        <ReportHeader onBack={handleBack} />
        <ReportError message={error} onRetry={() => {
          resetReport();
          startGeneration(
            researchData.topic,
            researchData.answer,
            researchData.sources,
            researchData.conversationHistory,
          );
        }} />
      </div>
    );
  }

  if (!report) return null;

  return (
    <div className="min-h-screen bg-gray-950 text-gray-100 flex flex-col">
      <ReportHeader
        onBack={handleBack}
        title={report.title}
        subtitle={report.subtitle}
      />

      <ReportToolbar
        generating={generating}
        exporting={exporting}
        pptExporting={pptExporting}
        onPreviewPDF={handlePreviewPDF}
        onExportPDF={handleExport}
        onExportPPT={downloadPPT}
        onBack={handleBack}
        sidebarOpen={sidebarOpen}
        onToggleSidebar={() => setSidebarOpen(!sidebarOpen)}
      />

      {error && (
        <div className="max-w-3xl mx-auto px-4 py-2">
          <div className="rounded-lg bg-red-500/10 border border-red-500/20 px-4 py-2 text-sm text-red-400">
            {error}
          </div>
        </div>
      )}

      <div className="flex-1 flex overflow-hidden">
        <ReportSidebar
          sections={SECTIONS}
          activeSection={activeSection}
          onSectionClick={scrollToSection}
          isOpen={sidebarOpen}
          onToggle={() => setSidebarOpen(!sidebarOpen)}
        />

        <div
          ref={previewRef}
          className="flex-1 overflow-y-auto"
        >
          <div className="w-full max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
            <div
              ref={(el) => (sectionRefs.current["overview"] = el)}
              data-section="overview"
            >
              <ReportOverview report={report} onEditTitle={updateTitle} onEditSubtitle={updateSubtitle} />
            </div>

            <div
              ref={(el) => (sectionRefs.current["executive_summary"] = el)}
              data-section="executive_summary"
            >
              <ExecutiveSummary
                content={report.executive_summary}
                onEdit={(val) => updateSection("executive_summary", val)}
                onRegenerate={() => regenerate(
                  researchData.topic, researchData.answer, researchData.sources,
                  "executive_summary", researchData.conversationHistory,
                )}
                isRegenerating={regeneratingSection === "executive_summary"}
              />
            </div>

            <div
              ref={(el) => (sectionRefs.current["key_findings"] = el)}
              data-section="key_findings"
            >
              <KeyFindings
                findings={report.key_findings}
                onEdit={(val) => updateSection("key_findings", val)}
                onRegenerate={() => regenerate(
                  researchData.topic, researchData.answer, researchData.sources,
                  "key_findings", researchData.conversationHistory,
                )}
                isRegenerating={regeneratingSection === "key_findings"}
              />
            </div>

            <div
              ref={(el) => (sectionRefs.current["detailed_analysis"] = el)}
              data-section="detailed_analysis"
            >
              <AnalysisSection
                content={report.detailed_analysis}
                onEdit={(val) => updateSection("detailed_analysis", val)}
                onRegenerate={() => regenerate(
                  researchData.topic, researchData.answer, researchData.sources,
                  "detailed_analysis", researchData.conversationHistory,
                )}
                isRegenerating={regeneratingSection === "detailed_analysis"}
              />
            </div>

            <div
              ref={(el) => (sectionRefs.current["evidence"] = el)}
              data-section="evidence"
            >
              <EvidenceSection
                content={report.evidence_summary}
                sources={researchData.sources}
                onEdit={(val) => updateSection("evidence", val)}
                onRegenerate={() => regenerate(
                  researchData.topic, researchData.answer, researchData.sources,
                  "evidence", researchData.conversationHistory,
                )}
                isRegenerating={regeneratingSection === "evidence"}
              />
            </div>

            <div
              ref={(el) => (sectionRefs.current["conclusion"] = el)}
              data-section="conclusion"
            >
              <ConclusionSection
                content={report.conclusion}
                onEdit={(val) => updateSection("conclusion", val)}
                onRegenerate={() => regenerate(
                  researchData.topic, researchData.answer, researchData.sources,
                  "conclusion", researchData.conversationHistory,
                )}
                isRegenerating={regeneratingSection === "conclusion"}
              />
            </div>

            <div
              ref={(el) => (sectionRefs.current["references"] = el)}
              data-section="references"
            >
              <ReferencesSection references={report.references} />
            </div>
          </div>
        </div>
      </div>

      {pdfPreview && (
        <ReportPreview url={pdfPreview} onClose={closePdfPreview} />
      )}
    </div>
  );
}

function ReportOverview({ report, onEditTitle, onEditSubtitle }) {
  const [editingTitle, setEditingTitle] = useState(false);
  const [editingSubtitle, setEditingSubtitle] = useState(false);
  const [titleVal, setTitleVal] = useState(report.title);
  const [subtitleVal, setSubtitleVal] = useState(report.subtitle);

  useEffect(() => { setTitleVal(report.title); }, [report.title]);
  useEffect(() => { setSubtitleVal(report.subtitle); }, [report.subtitle]);

  return (
    <div className="rounded-xl border border-gray-800 bg-gray-900/60 p-6 sm:p-8 mb-4">
      <div className="flex items-center gap-2 text-xs text-gray-500 mb-4">
        <FileText className="w-3.5 h-3.5" />
        <span className="uppercase tracking-wider font-medium">Report Overview</span>
      </div>

      {editingTitle ? (
        <input
          autoFocus
          value={titleVal}
          onChange={(e) => setTitleVal(e.target.value)}
          onBlur={() => { onEditTitle(titleVal); setEditingTitle(false); }}
          onKeyDown={(e) => { if (e.key === "Enter") { onEditTitle(titleVal); setEditingTitle(false); }}}
          className="w-full text-2xl sm:text-3xl font-bold text-gray-100 bg-transparent border-b border-indigo-500/50 focus:outline-none pb-1 mb-2"
        />
      ) : (
        <h1
          onClick={() => setEditingTitle(true)}
          className="text-2xl sm:text-3xl font-bold text-gray-100 mb-2 cursor-text hover:text-white transition-colors"
          title="Click to edit"
        >
          {report.title}
        </h1>
      )}

      {editingSubtitle ? (
        <input
          autoFocus
          value={subtitleVal}
          onChange={(e) => setSubtitleVal(e.target.value)}
          onBlur={() => { onEditSubtitle(subtitleVal); setEditingSubtitle(false); }}
          onKeyDown={(e) => { if (e.key === "Enter") { onEditSubtitle(subtitleVal); setEditingSubtitle(false); }}}
          className="w-full text-sm text-gray-400 bg-transparent border-b border-gray-700 focus:outline-none pb-1 mb-3"
        />
      ) : (
        <p
          onClick={() => setEditingSubtitle(true)}
          className="text-sm text-gray-400 mb-3 cursor-text hover:text-gray-300 transition-colors"
          title="Click to edit"
        >
          {report.subtitle}
        </p>
      )}

      {report.topic && (
        <p className="text-xs text-gray-600">
          Topic: <span className="text-gray-500">{report.topic}</span>
        </p>
      )}
      {report.generated_at && (
        <p className="text-xs text-gray-600 mt-1">
          Generated: <span className="text-gray-500">{report.generated_at}</span>
        </p>
      )}
    </div>
  );
}
