const API_BASE = import.meta.env.VITE_API_BASE_URL;

export async function researchTopic(topic, conversationHistory = []) {
  const res = await fetch(`${API_BASE}/research`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ topic, conversation_history: conversationHistory }),
  });

  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (body.detail) message = body.detail;
    } catch {}
    throw new Error(message);
  }

  return res.json();
}
