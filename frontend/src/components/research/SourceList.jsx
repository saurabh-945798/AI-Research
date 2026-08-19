import SourceCard from "./SourceCard";

export default function SourceList({ sources }) {
  if (!sources || sources.length === 0) return null;

  const seen = new Set();
  const unique = sources.filter((s) => {
    if (seen.has(s.url)) return false;
    seen.add(s.url);
    return true;
  });

  return (
    <div className="mt-6 pt-6 border-t border-gray-800/60">
      <h3 className="text-xs font-medium text-gray-500 uppercase tracking-wider mb-3">
        Sources
      </h3>
      <div className="grid gap-2 sm:grid-cols-2">
        {unique.map((s, i) => (
          <SourceCard key={s.url || i} source={s} />
        ))}
      </div>
    </div>
  );
}
