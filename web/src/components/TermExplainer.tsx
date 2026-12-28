import { useId, useState } from 'react';

interface TermExplainerProps {
  label: string;
  term: string;
  explanation: string;
}

export function TermExplainer({ label, term, explanation }: TermExplainerProps) {
  const [open, setOpen] = useState(false);
  const panelId = useId();

  return (
    <div className="w-full">
      <div className="flex items-center justify-between gap-2">
        <span className="text-xs font-medium text-ink-secondary">{label}</span>
        <button
          type="button"
          onClick={() => setOpen((prev) => !prev)}
          aria-expanded={open}
          aria-controls={panelId}
          aria-label={`Explain ${term}`}
          title={`What does ${term} mean?`}
          className="min-h-[44px] min-w-[44px] -my-3 -mr-2.5 shrink-0 flex items-center justify-center rounded text-ink-muted hover:text-ink-primary cursor-pointer transition-colors"
        >
          <span
            aria-hidden="true"
            className={`w-5 h-5 rounded-full border text-[11px] font-semibold flex items-center justify-center ${
              open
                ? 'border-spend bg-spend text-on-active'
                : 'border-hairline bg-subtle text-ink-secondary'
            }`}
          >
            ?
          </span>
        </button>
      </div>

      {open && (
        <div
          id={panelId}
          role="note"
          className="mt-2 p-2.5 rounded border border-hairline bg-subtle text-xs leading-relaxed text-ink-secondary"
        >
          <strong className="font-semibold text-ink-primary">{term}:</strong> {explanation}
        </div>
      )}
    </div>
  );
}
