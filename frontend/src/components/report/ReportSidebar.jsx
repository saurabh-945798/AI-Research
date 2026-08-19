import { FileText } from "lucide-react";

export default function ReportSidebar({ sections, activeSection, onSectionClick, isOpen }) {
  if (!isOpen) return null;

  return (
    <aside className="hidden sm:flex w-56 shrink-0 border-r border-gray-800/60 bg-gray-950/50 flex-col overflow-y-auto">
      <div className="px-4 py-4">
        <p className="text-xs font-medium text-gray-500 uppercase tracking-wider mb-3">
          Report Sections
        </p>
        <nav className="space-y-1">
          {sections.map((sec) => {
            const isActive = activeSection === sec.id;
            return (
              <button
                key={sec.id}
                onClick={() => onSectionClick(sec.id)}
                className={`w-full text-left rounded-lg px-3 py-2 text-sm transition-colors cursor-pointer ${
                  isActive
                    ? "bg-indigo-600/15 text-indigo-300 border border-indigo-500/20"
                    : "text-gray-400 hover:text-gray-200 hover:bg-gray-900/50 border border-transparent"
                }`}
              >
                <span className="flex items-center gap-2">
                  <sec.icon className="w-3.5 h-3.5 shrink-0" />
                  {sec.label}
                </span>
              </button>
            );
          })}
        </nav>
      </div>
    </aside>
  );
}
