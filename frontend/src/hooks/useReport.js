import { useState, useCallback } from "react";
import { generateReport, regenerateSection, exportPDF, exportPPT } from "../services/reportApi";

function sanitizeFilename(title) {
  return (title || "AI-Research-Report")
    .replace(/[^\w\s-]/g, "")
    .replace(/\s+/g, "-")
    .replace(/-{2,}/g, "-")
    .slice(0, 80) || "AI-Research-Report";
}

function downloadBlob(blob, filename) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}

export default function useReport() {
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [pptExporting, setPptExporting] = useState(false);
  const [pdfPreview, setPdfPreview] = useState(null);
  const [editingSections, setEditingSections] = useState({});
  const [regeneratingSection, setRegeneratingSection] = useState(null);
  const [error, setError] = useState(null);

  const startGeneration = useCallback(
    async (topic, answer, sources, conversationHistory) => {
      setLoading(true);
      setError(null);
      setReport(null);

      try {
        const result = await generateReport(topic, answer, sources, conversationHistory);
        setReport(result);
        setEditingSections({});
        return result;
      } catch (err) {
        setError(err.message || "Report generation failed.");
        throw err;
      } finally {
        setLoading(false);
      }
    },
    [],
  );

  const updateSection = useCallback((sectionType, newContent) => {
    setReport((prev) => {
      if (!prev) return prev;
      const updated = { ...prev };

      switch (sectionType) {
        case "executive_summary":
          updated.executive_summary = newContent;
          break;
        case "introduction":
          updated.introduction = newContent;
          break;
        case "key_findings":
          updated.key_findings = newContent.split("\n").filter((l) => l.trim());
          break;
        case "detailed_analysis":
          updated.detailed_analysis = newContent;
          break;
        case "evidence":
          updated.evidence_summary = newContent;
          break;
        case "conclusion":
          updated.conclusion = newContent;
          break;
        case "title":
          updated.title = newContent;
          break;
        default:
          break;
      }

      return updated;
    });
  }, []);

  const updateTitle = useCallback((newTitle) => {
    setReport((prev) => (prev ? { ...prev, title: newTitle } : prev));
  }, []);

  const updateSubtitle = useCallback((newSubtitle) => {
    setReport((prev) => (prev ? { ...prev, subtitle: newSubtitle } : prev));
  }, []);

  const regenerate = useCallback(
    async (topic, answer, sources, sectionType, conversationHistory) => {
      setRegeneratingSection(sectionType);
      setError(null);

      try {
        const result = await regenerateSection(
          topic,
          answer,
          sources,
          sectionType,
          report?.sections || [],
          conversationHistory,
        );
        const section = result.section;
        setReport((prev) => {
          if (!prev) return prev;
          const updated = { ...prev };

          switch (section.section_type) {
            case "executive_summary":
              updated.executive_summary = section.content;
              break;
            case "introduction":
              updated.introduction = section.content;
              break;
            case "key_findings":
              updated.key_findings = section.items.length > 0 ? section.items : section.content.split("\n").filter((l) => l.trim());
              break;
            case "detailed_analysis":
              updated.detailed_analysis = section.content;
              break;
            case "evidence":
              updated.evidence_summary = section.content;
              break;
            case "conclusion":
              updated.conclusion = section.content;
              break;
            default:
              break;
          }

          return updated;
        });
      } catch (err) {
        setError(err.message || "Section regeneration failed.");
      } finally {
        setRegeneratingSection(null);
      }
    },
    [report],
  );

  const generatePDFPreview = useCallback(async () => {
    if (!report) return;
    setGenerating(true);
    setError(null);

    try {
      const blob = await exportPDF(report);
      const url = URL.createObjectURL(blob);
      setPdfPreview(url);
      return url;
    } catch (err) {
      setError(err.message || "PDF generation failed.");
      throw err;
    } finally {
      setGenerating(false);
    }
  }, [report]);

  const downloadPDF = useCallback(async () => {
    if (!report) return;
    setExporting(true);
    setError(null);

    try {
      const blob = await exportPDF(report);
      const filename = sanitizeFilename(report.title) + ".pdf";
      downloadBlob(blob, filename);
    } catch (err) {
      setError(err.message || "PDF export failed.");
    } finally {
      setExporting(false);
    }
  }, [report]);

  const downloadPPT = useCallback(async () => {
    if (!report) return;
    setPptExporting(true);
    setError(null);

    try {
      const blob = await exportPPT(report);
      const filename = sanitizeFilename(report.title) + ".pptx";
      downloadBlob(blob, filename);
    } catch (err) {
      setError(err.message || "PPT export failed.");
    } finally {
      setPptExporting(false);
    }
  }, [report]);

  const closePdfPreview = useCallback(() => {
    if (pdfPreview) {
      URL.revokeObjectURL(pdfPreview);
    }
    setPdfPreview(null);
  }, [pdfPreview]);

  const resetReport = useCallback(() => {
    if (pdfPreview) {
      URL.revokeObjectURL(pdfPreview);
    }
    setReport(null);
    setLoading(false);
    setGenerating(false);
    setExporting(false);
    setPptExporting(false);
    setPdfPreview(null);
    setEditingSections({});
    setRegeneratingSection(null);
    setError(null);
  }, [pdfPreview]);

  return {
    report,
    loading,
    generating,
    exporting,
    pptExporting,
    pdfPreview,
    editingSections,
    regeneratingSection,
    error,
    startGeneration,
    updateSection,
    updateTitle,
    updateSubtitle,
    regenerate,
    generatePDFPreview,
    downloadPDF,
    downloadPPT,
    closePdfPreview,
    resetReport,
    setError,
  };
}
