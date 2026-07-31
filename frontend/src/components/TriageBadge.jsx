const STYLES = {
  I: 'bg-red-600 text-white',
  II: 'bg-orange-500 text-white',
  III: 'bg-yellow-400 text-slate-900',
  IV: 'bg-green-600 text-white',
};

const LABELS = {
  I: 'Emergencia',
  II: 'Urgente',
  III: 'Prioritario',
  IV: 'No urgente',
};

export function TriageBadge({ level }) {
  if (!level) return null;
  const style = STYLES[level] || 'bg-slate-500 text-white';
  return (
    <span
      className={`inline-flex items-center gap-2 rounded-full px-3 py-1 text-sm font-semibold ${style}`}
    >
      <span className="rounded-full bg-white/20 px-2 py-0.5 text-xs">
        Triage {level}
      </span>
      {LABELS[level]}
    </span>
  );
}
