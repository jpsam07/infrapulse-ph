import { useLayoutEffect, useRef, useState } from 'react';

interface CurrencyInputProps {
  id: string;
  label: string;
  value: number;
  onChange: (nextNumeric: number) => void;
  placeholder?: string;
}

const PREFIX = 'PHP ';

/**
 * Formats a raw string into ISO 4217 PHP currency format with commas and up to 2 decimals.
 * Example: "95000000.5" -> { display: "PHP 95,000,000.5", numeric: 95000000.5 }
 */
export function formatPhpLiveInput(raw: string): { display: string; numeric: number } {
  const cleaned = raw.replace(/[^0-9.]/g, '');
  if (!cleaned) {
    return { display: '', numeric: 0 };
  }

  const firstDot = cleaned.indexOf('.');
  let intPart = firstDot === -1 ? cleaned : cleaned.slice(0, firstDot);
  let decPart = firstDot === -1 ? '' : cleaned.slice(firstDot + 1).replace(/\./g, '').slice(0, 2);

  if (intPart === '' && firstDot !== -1) {
    intPart = '0';
  }
  intPart = intPart.replace(/^0+(?=\d)/, '');

  const groupedInt = intPart.replace(/\B(?=(\d{3})+(?!\d))/g, ',');
  const suffix = firstDot !== -1 ? `.${decPart}` : '';
  const display = `${PREFIX}${groupedInt}${suffix}`;
  const numeric = Number(`${intPart || '0'}${decPart ? `.${decPart}` : ''}`) || 0;
  return { display, numeric };
}

export function formatPhpInitial(value: number): string {
  if (!Number.isFinite(value) || value === 0) return '';
  const fixed = Number.isInteger(value) ? String(value) : value.toFixed(2).replace(/0$/, '');
  return formatPhpLiveInput(fixed).display;
}

function countMeaningfulChars(text: string, upto: number): number {
  let count = 0;
  for (let i = 0; i < Math.min(upto, text.length); i++) {
    const ch = text[i];
    if ((ch >= '0' && ch <= '9') || ch === '.') {
      count += 1;
    }
  }
  return count;
}

function findIndexForMeaningfulCount(formatted: string, targetCount: number): number {
  if (targetCount <= 0) return formatted.startsWith(PREFIX) ? PREFIX.length : 0;
  let seen = 0;
  for (let i = 0; i < formatted.length; i++) {
    const ch = formatted[i];
    if ((ch >= '0' && ch <= '9') || ch === '.') {
      seen += 1;
      if (seen === targetCount) {
        return i + 1;
      }
    }
  }
  return formatted.length;
}

export function CurrencyInput({
  id,
  label,
  value,
  onChange,
  placeholder = 'PHP 95,000,000.00',
}: CurrencyInputProps) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const pendingCaretRef = useRef<number | null>(null);
  const [display, setDisplay] = useState(() => formatPhpInitial(value));

  useLayoutEffect(() => {
    if (pendingCaretRef.current !== null && inputRef.current) {
      const pos = pendingCaretRef.current;
      inputRef.current.setSelectionRange(pos, pos);
      pendingCaretRef.current = null;
    }
  }, [display]);

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const raw = e.target.value;
    const caret = e.target.selectionStart ?? raw.length;
    const meaningfulBeforeCaret = countMeaningfulChars(raw, caret);

    const { display: nextDisplay, numeric } = formatPhpLiveInput(raw);
    pendingCaretRef.current = nextDisplay
      ? findIndexForMeaningfulCount(nextDisplay, meaningfulBeforeCaret)
      : 0;

    setDisplay(nextDisplay);
    onChange(numeric);
  };

  return (
    <div>
      <label htmlFor={id} className="block text-xs font-medium text-ink-secondary mb-1">
        {label}
      </label>
      <input
        ref={inputRef}
        id={id}
        type="text"
        inputMode="decimal"
        autoComplete="off"
        value={display}
        onChange={handleChange}
        placeholder={placeholder}
        className="w-full min-h-[44px] px-3 rounded border border-hairline bg-card font-mono-tabular text-sm text-ink-primary placeholder:text-ink-muted"
      />
    </div>
  );
}
