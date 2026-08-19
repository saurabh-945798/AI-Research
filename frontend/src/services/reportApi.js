const API_BASE = import.meta.env.VITE_API_BASE_URL;

export async function generateReport(topic, answer, sources, conversationHistory = []) {
  const res = await fetch(`${API_BASE}/report`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ topic, answer, sources, conversation_history: conversationHistory }),
  });

  if (!res.ok) {
    let message = `Report generation failed (${res.status})`;
    try {
      const body = await res.json();
      if (body.detail) message = body.detail;
    } catch {}
    throw new Error(message);
  }

  return res.json();
}

export async function regenerateSection(topic, answer, sources, sectionType, currentSections, conversationHistory = []) {
  const res = await fetch(`${API_BASE}/report/regenerate-section`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      topic,
      answer,
      sources,
      section_type: sectionType,
      current_sections: currentSections,
      conversation_history: conversationHistory,
    }),
  });

  if (!res.ok) {
    let message = `Section regeneration failed (${res.status})`;
    try {
      const body = await res.json();
      if (body.detail) message = body.detail;
    } catch {}
    throw new Error(message);
  }

  return res.json();
}

export async function exportPDF(report) {
  const res = await fetch(`${API_BASE}/report/pdf`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ report }),
  });

  if (!res.ok) {
    let message = `PDF generation failed (${res.status})`;
    try {
      const body = await res.json();
      if (body.detail) message = body.detail;
    } catch {}
    throw new Error(message);
  }

  return res.blob();
}

export async function exportPPT(report) {
  const res = await fetch(`${API_BASE}/report/ppt`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ report }),
  });

  if (!res.ok) {
    let message = `PPT generation failed (${res.status})`;
    try {
      const body = await res.json();
      if (body.detail) message = body.detail;
    } catch {}
    throw new Error(message);
  }

  return res.blob();
}

export async function planReport(topic, answer, sources, conversationHistory = []) {
  const res = await fetch(`${API_BASE}/report/plan`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ topic, answer, sources, conversation_history: conversationHistory }),
  });

  if (!res.ok) {
    let message = `Report planning failed (${res.status})`;
    try {
      const body = await res.json();
      if (body.detail) message = body.detail;
    } catch {}
    throw new Error(message);
  }

  return res.json();
}

export async function generatePresentation(report, plan = null, config = null) {
  const body = { report };
  if (plan) body.plan = plan;
  if (config) body.config = config;
  const res = await fetch(`${API_BASE}/presentation/generate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });

  if (!res.ok) {
    let message = `Presentation generation failed (${res.status})`;
    try {
      const body = await res.json();
      if (body.detail) message = body.detail;
    } catch {}
    throw new Error(message);
  }

  return res.blob();
}

export async function planPresentation(report) {
  const res = await fetch(`${API_BASE}/presentation/plan`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ report }),
  });

  if (!res.ok) {
    let message = `Presentation planning failed (${res.status})`;
    try {
      const body = await res.json();
      if (body.detail) message = body.detail;
    } catch {}
    throw new Error(message);
  }

  return res.json();
}
