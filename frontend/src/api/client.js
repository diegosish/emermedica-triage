const API_BASE =
  import.meta.env.VITE_API_BASE || 'http://localhost:8000';

async function post(path, body) {
  const res = await fetch(`${API_BASE}${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    let detail = 'Error del servidor.';
    try {
      const data = await res.json();
      detail = data.detail || detail;
    } catch (_) {}
    throw new Error(detail);
  }
  return res.json();
}

export const api = {
  chat: (sessionId, message) =>
    post('/chat', { session_id: sessionId, message }),
  triage: (payload) => post('/triage', payload),
  atencion: (sessionId) => post('/atencion', { session_id: sessionId }),
};
