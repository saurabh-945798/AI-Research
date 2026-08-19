import { FileText } from "lucide-react";
import useResearch from "../hooks/useResearch";
import ResearchHeader from "../components/layout/ResearchHeader";
import ResearchInput from "../components/research/ResearchInput";
import EmptyState from "../components/research/EmptyState";
import LoadingState from "../components/research/LoadingState";
import ConversationMessage from "../components/research/ConversationMessage";
import ErrorState from "../components/research/ErrorState";

export default function Research({ onGenerateReport }) {
  const {
    input,
    setInput,
    messages,
    loading,
    error,
    hasSubmitted,
    submitResearch,
    resetResearch,
  } = useResearch();

  const handleSelectExample = (text) => {
    setInput(text);
    submitResearch(text);
  };

  const handleRetry = () => {
    const lastUserMsg = [...messages].reverse().find((m) => m.role === "user");
    if (lastUserMsg) submitResearch(lastUserMsg.content);
  };

  const handleGenerateReport = () => {
    const lastAssistant = [...messages].reverse().find((m) => m.role === "assistant");
    const lastUser = [...messages].reverse().find((m) => m.role === "user");
    if (!lastAssistant || !lastUser) return;

    const conversationHistory = messages.map((m) => ({
      role: m.role,
      content: m.role === "assistant" ? m.answer || m.content : m.content,
    }));

    onGenerateReport({
      topic: lastUser.content,
      answer: lastAssistant.answer || lastAssistant.content,
      sources: lastAssistant.sources || [],
      conversationHistory,
    });
  };

  const lastAssistantMsg = [...messages].reverse().find((m) => m.role === "assistant");

  return (
    <div className="min-h-screen bg-gray-950 text-gray-100 flex flex-col">
      <ResearchHeader onReset={resetResearch} hasSubmitted={hasSubmitted} />

      <main className="flex-1 flex flex-col">
        {!hasSubmitted && (
          <div className="pt-8 sm:pt-12 pb-6">
            <ResearchInput
              topic={input}
              setTopic={setInput}
              onSubmit={submitResearch}
              loading={loading}
            />
          </div>
        )}

        {hasSubmitted && (
          <div className="flex-1 flex flex-col">
            <div className="flex-1 overflow-y-auto pb-4">
              <div className="w-full max-w-3xl mx-auto px-4 sm:px-6 py-6 space-y-4">
                {messages.map((msg, i) => (
                  <ConversationMessage key={i} message={msg} />
                ))}
                {loading && <LoadingState />}
              </div>

              {!loading && lastAssistantMsg && (
                <div className="w-full max-w-3xl mx-auto px-4 sm:px-6 pb-4">
                  <div className="flex justify-center">
                    <button
                      onClick={handleGenerateReport}
                      className="inline-flex items-center gap-2 rounded-lg bg-indigo-600/15 border border-indigo-500/25 px-4 py-2.5 text-sm font-medium text-indigo-300 hover:text-indigo-200 hover:bg-indigo-600/25 hover:border-indigo-500/35 transition-all cursor-pointer"
                    >
                      <FileText className="w-4 h-4" />
                      Generate Report
                    </button>
                  </div>
                </div>
              )}
            </div>

            {!loading && error && (
              <ErrorState message={error} onRetry={handleRetry} />
            )}

            <div className="sticky bottom-0 bg-gray-950/90 backdrop-blur-md border-t border-gray-800/60 py-4">
              <ResearchInput
                topic={input}
                setTopic={setInput}
                onSubmit={submitResearch}
                loading={loading}
                placeholder="Ask a follow-up..."
              />
            </div>
          </div>
        )}

        {!hasSubmitted && !loading && (
          <EmptyState onSelectExample={handleSelectExample} />
        )}
      </main>
    </div>
  );
}
