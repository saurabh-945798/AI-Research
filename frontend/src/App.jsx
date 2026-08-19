import { useState, useCallback } from "react";
import Research from "./pages/Research";
import ReportWorkspace from "./components/report/ReportWorkspace";

export default function App() {
  const [view, setView] = useState("research");
  const [researchData, setResearchData] = useState(null);

  const handleGenerateReport = useCallback((data) => {
    setResearchData(data);
    setView("report");
  }, []);

  const handleBackToResearch = useCallback(() => {
    setView("research");
  }, []);

  if (view === "report" && researchData) {
    return (
      <ReportWorkspace
        researchData={researchData}
        onBack={handleBackToResearch}
      />
    );
  }

  return <Research onGenerateReport={handleGenerateReport} />;
}
