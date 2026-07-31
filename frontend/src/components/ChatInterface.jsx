import { useEffect, useRef, useState } from 'react';
import { api } from '../api/client.js';
import { Message } from './Message.jsx';
import { AttentionCard } from './AttentionCard.jsx';

const INITIAL_GREETING = {
  role: 'assistant',
  content:
    'Hola, soy tu asistente auxiliar de Emermédica. Cuéntame qué síntomas estás sintiendo y desde cuándo. Recuerda: no soy médico y no doy diagnósticos; te ayudo a orientar tu atención.',
};

export function ChatInterface() {
  const [messages, setMessages] = useState([INITIAL_GREETING]);
  const [input, setInput] = useState('');
  const [sessionId, setSessionId] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [triage, setTriage] = useState(null);
  const [atencion, setAtencion] = useState(null);
  const scrollRef = useRef(null);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, loading, atencion]);

  async function handleSend() {
    const text = input.trim();
    if (!text || loading) return;

    setError(null);
    setMessages((m) => [...m, { role: 'user', content: text }]);
    setInput('');
    setLoading(true);

    try {
      const res = await api.chat(sessionId, text);
      if (!sessionId) setSessionId(res.session_id);
      setMessages((m) => [
        ...m,
        { role: 'assistant', content: res.assistant_message },
      ]);
      if (res.triage) setTriage(res.triage);
      if (res.atencion) setAtencion(res.atencion);
    } catch (err) {
      setError(err.message || 'Error de conexión con el backend.');
    } finally {
      setLoading(false);
    }
  }

  function handleReset() {
    setMessages([INITIAL_GREETING]);
    setSessionId(null);
    setTriage(null);
    setAtencion(null);
    setError(null);
    setInput('');
  }

  function handleKeyDown(e) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  }

  return (
    <div className="flex h-full flex-col">
      <div className="flex items-center justify-between border-b border-slate-200 bg-white px-6 py-3 shadow-sm">
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-emermedica-red text-white font-bold">
            e
          </div>
          <div>
            <div className="text-sm font-semibold text-slate-900">
              Emermédica · Asistente de Triage
            </div>
            <div className="text-xs text-slate-500">
              Auxiliar de enfermería digital · Apoyo a la decisión clínica
            </div>
          </div>
        </div>
        <button
          onClick={handleReset}
          className="rounded-md border border-slate-200 px-3 py-1 text-xs text-slate-600 hover:bg-slate-50"
        >
          Nueva conversación
        </button>
      </div>

      <div
        ref={scrollRef}
        className="chat-scroll flex-1 overflow-y-auto px-4 py-6 md:px-8"
      >
        <div className="mx-auto max-w-3xl">
          {messages.map((m, i) => (
            <Message key={i} role={m.role} content={m.content} />
          ))}
          {loading && (
            <div className="flex justify-start mb-3">
              <div className="rounded-2xl border border-slate-200 bg-white px-4 py-2 text-sm text-slate-500 shadow-sm">
                <span className="inline-block animate-pulse">Analizando…</span>
              </div>
            </div>
          )}
          {atencion && <AttentionCard triage={triage} atencion={atencion} />}
          {error && (
            <div className="mt-3 rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-800">
              {error}
            </div>
          )}
        </div>
      </div>

      <div className="border-t border-slate-200 bg-white px-4 py-3 md:px-8">
        <div className="mx-auto flex max-w-3xl items-end gap-2">
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Describe tus síntomas..."
            rows={2}
            className="flex-1 resize-none rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-emermedica-navy focus:outline-none focus:ring-1 focus:ring-emermedica-navy"
            disabled={loading}
          />
          <button
            onClick={handleSend}
            disabled={loading || !input.trim()}
            className="rounded-lg bg-emermedica-navy px-5 py-2.5 text-sm font-medium text-white shadow-sm hover:bg-slate-800 disabled:cursor-not-allowed disabled:bg-slate-300"
          >
            Enviar
          </button>
        </div>
        <div className="mx-auto mt-2 max-w-3xl text-center text-xs text-slate-400">
          Sesión: {sessionId ? sessionId.slice(0, 12) + '…' : 'nueva'} · Enter
          envía · Shift+Enter salto de línea
        </div>
      </div>
    </div>
  );
}
