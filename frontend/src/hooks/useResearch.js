import { useState, useCallback } from "react";
import { researchTopic } from "../services/researchApi";

export default function useResearch() {
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const hasSubmitted = messages.length > 0;

  const submitResearch = useCallback(
    async (overrideTopic) => {
      const raw = typeof overrideTopic === "string" ? overrideTopic : input;
      const q = (raw || "").trim();
      if (!q || loading) return;

      setInput("");
      setLoading(true);
      setError(null);

      const userMessage = { role: "user", content: q };
      setMessages((prev) => [...prev, userMessage]);

      const conversationHistory = [...messages, userMessage].map((m) => ({
        role: m.role,
        content: m.role === "assistant" ? m.answer || m.content : m.content,
      }));

      try {
        const data = await researchTopic(q, conversationHistory);
        const assistantMessage = {
          role: "assistant",
          content: data.answer || "",
          answer: data.answer || "",
          sources: data.sources || [],
          usedWebSearch: data.used_web_search || false,
        };
        setMessages((prev) => [...prev, assistantMessage]);
      } catch (err) {
        setError(err.message || "Something went wrong.");
        setMessages((prev) => prev.slice(0, -1));
      } finally {
        setLoading(false);
      }
    },
    [input, loading, messages],
  );

  const resetResearch = useCallback(() => {
    setInput("");
    setMessages([]);
    setLoading(false);
    setError(null);
  }, []);

  return {
    input,
    setInput,
    messages,
    loading,
    error,
    hasSubmitted,
    submitResearch,
    resetResearch,
  };
}
