export function Message({ role, content }) {
  const isUser = role === 'user';
  return (
    <div className={`flex ${isUser ? 'justify-end' : 'justify-start'} mb-3`}>
      <div
        className={`max-w-[80%] rounded-2xl px-4 py-2.5 text-sm leading-relaxed shadow-sm ${
          isUser
            ? 'bg-emermedica-navy text-white rounded-br-sm'
            : 'bg-white text-slate-800 rounded-bl-sm border border-slate-200'
        }`}
      >
        {!isUser && (
          <div className="mb-1 text-xs font-semibold text-emermedica-red">
            Asistente Emermédica
          </div>
        )}
        <div className="whitespace-pre-wrap">{content}</div>
      </div>
    </div>
  );
}
