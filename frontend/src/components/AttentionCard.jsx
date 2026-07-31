import { TriageBadge } from './TriageBadge.jsx';

export function AttentionCard({ triage, atencion }) {
  if (!triage || !atencion) return null;

  return (
    <div className="mt-4 rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-base font-semibold text-slate-900">
          Atención médica estructurada
        </h3>
        <TriageBadge level={atencion.triage} />
      </div>

      <dl className="grid grid-cols-1 gap-3 text-sm md:grid-cols-2">
        <div>
          <dt className="text-xs font-medium uppercase tracking-wide text-slate-500">
            Especialidad sugerida
          </dt>
          <dd className="text-slate-800">{atencion.especialidadSugerida}</dd>
        </div>
        <div>
          <dt className="text-xs font-medium uppercase tracking-wide text-slate-500">
            Prioridad
          </dt>
          <dd className="text-slate-800">{atencion.prioridad}</dd>
        </div>
      </dl>

      <div className="mt-4">
        <div className="text-xs font-medium uppercase tracking-wide text-slate-500">
          Resumen clínico
        </div>
        <p className="mt-1 rounded-md bg-slate-50 p-3 text-sm leading-relaxed text-slate-800">
          {atencion.resumenClinico}
        </p>
      </div>

      {atencion.sintomasReportados?.length > 0 && (
        <div className="mt-4">
          <div className="text-xs font-medium uppercase tracking-wide text-slate-500">
            Síntomas reportados
          </div>
          <div className="mt-1 flex flex-wrap gap-1.5">
            {atencion.sintomasReportados.map((s, i) => (
              <span
                key={i}
                className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs text-slate-700"
              >
                {s}
              </span>
            ))}
          </div>
        </div>
      )}

      {atencion.banderasRojas?.length > 0 && (
        <div className="mt-4">
          <div className="text-xs font-medium uppercase tracking-wide text-red-600">
            Banderas rojas identificadas
          </div>
          <ul className="mt-1 list-disc pl-5 text-sm text-slate-800">
            {atencion.banderasRojas.map((s, i) => (
              <li key={i}>{s}</li>
            ))}
          </ul>
        </div>
      )}

      {atencion.recomendacionesInmediatas?.length > 0 && (
        <div className="mt-4">
          <div className="text-xs font-medium uppercase tracking-wide text-slate-500">
            Recomendaciones inmediatas
          </div>
          <ul className="mt-1 list-disc pl-5 text-sm text-slate-800">
            {atencion.recomendacionesInmediatas.map((s, i) => (
              <li key={i}>{s}</li>
            ))}
          </ul>
        </div>
      )}

      {triage.protocolosConsultados?.length > 0 && (
        <div className="mt-4 border-t border-slate-100 pt-3">
          <div className="text-xs font-medium uppercase tracking-wide text-slate-500">
            Protocolos consultados (RAG)
          </div>
          <ul className="mt-1 list-disc pl-5 text-xs text-slate-600">
            {triage.protocolosConsultados.map((p, i) => (
              <li key={i}>{p}</li>
            ))}
          </ul>
        </div>
      )}

      <p className="mt-4 rounded-md bg-yellow-50 p-2.5 text-xs text-yellow-900">
        ⚠️ {atencion.aclaracionLegal}
      </p>
    </div>
  );
}
