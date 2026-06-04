"use client";

interface AnalystNoteProps {
  note: string;
  label?: string;
}

export function AnalystNote({ note, label = "AgriSignal AI Brief" }: AnalystNoteProps) {
  if (!note) return null;
  return (
    <div className="rounded-xl border-l-4 border-primary bg-white p-6 shadow-sm">
      <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-secondary">
        {label}
      </p>
      <blockquote className="italic leading-relaxed text-gray-700">&ldquo;{note}&rdquo;</blockquote>
    </div>
  );
}
