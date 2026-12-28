import { useEffect, useId, useMemo, useRef, useState } from 'react';

export interface ComboboxOption {
  value: string;
  label: string;
  count: number;
  subtitle?: string;
}

interface SearchableComboboxProps {
  id: string;
  label: string;
  placeholder: string;
  value: string;
  options: ComboboxOption[];
  onChange: (nextValue: string) => void;
  maxVisible?: number;
}

export function SearchableCombobox({
  id,
  label,
  placeholder,
  value,
  options,
  onChange,
  maxVisible = 50,
}: SearchableComboboxProps) {
  const listboxId = useId();
  const containerRef = useRef<HTMLDivElement | null>(null);
  const [inputText, setInputText] = useState(value);
  const [open, setOpen] = useState(false);
  const [activeIndex, setActiveIndex] = useState(-1);

  useEffect(() => {
    setInputText(value);
  }, [value]);

  useEffect(() => {
    function handleOutside(event: MouseEvent) {
      if (containerRef.current && !containerRef.current.contains(event.target as Node)) {
        setOpen(false);
        setInputText(value);
      }
    }
    document.addEventListener('mousedown', handleOutside);
    return () => document.removeEventListener('mousedown', handleOutside);
  }, [value]);

  const matched = useMemo(() => {
    const q = inputText.trim().toLowerCase();
    if (!q) return options;
    const prefix: ComboboxOption[] = [];
    const contains: ComboboxOption[] = [];
    for (const opt of options) {
      const hayLabel = opt.label.toLowerCase();
      const haySub = opt.subtitle ? opt.subtitle.toLowerCase() : '';
      if (hayLabel.startsWith(q)) {
        prefix.push(opt);
      } else if (hayLabel.includes(q) || haySub.includes(q)) {
        contains.push(opt);
      }
    }
    return [...prefix, ...contains];
  }, [inputText, options]);

  const visibleOptions = matched.slice(0, maxVisible);

  const selectOption = (opt: ComboboxOption) => {
    onChange(opt.value);
    setInputText(opt.label);
    setOpen(false);
    setActiveIndex(-1);
  };

  const clearSelection = () => {
    onChange('');
    setInputText('');
    setActiveIndex(-1);
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'ArrowDown') {
      e.preventDefault();
      if (!open) {
        setOpen(true);
        setActiveIndex(0);
      } else if (visibleOptions.length > 0) {
        setActiveIndex((prev) => (prev + 1) % visibleOptions.length);
      }
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      if (open && visibleOptions.length > 0) {
        setActiveIndex((prev) => (prev <= 0 ? visibleOptions.length - 1 : prev - 1));
      }
    } else if (e.key === 'Enter' && open) {
      if (activeIndex >= 0 && activeIndex < visibleOptions.length) {
        e.preventDefault();
        selectOption(visibleOptions[activeIndex]);
      } else if (visibleOptions.length === 1) {
        e.preventDefault();
        selectOption(visibleOptions[0]);
      }
    } else if (e.key === 'Escape') {
      setOpen(false);
      setInputText(value);
      setActiveIndex(-1);
    }
  };

  return (
    <div ref={containerRef} className="relative">
      <label htmlFor={id} className="block text-xs font-medium text-ink-secondary mb-1">
        {label}
      </label>
      <div className="relative flex items-center">
        <input
          id={id}
          type="text"
          role="combobox"
          aria-expanded={open}
          aria-controls={listboxId}
          aria-autocomplete="list"
          aria-activedescendant={
            open && activeIndex >= 0 ? `${listboxId}-opt-${activeIndex}` : undefined
          }
          autoComplete="off"
          value={inputText}
          onFocus={() => {
            setOpen(true);
            setActiveIndex(-1);
          }}
          onChange={(e) => {
            const next = e.target.value;
            setInputText(next);
            setOpen(true);
            setActiveIndex(0);
            if (next === '' && value !== '') {
              onChange('');
            }
          }}
          onKeyDown={handleKeyDown}
          placeholder={placeholder}
          className="w-full min-h-[44px] pl-3 pr-10 rounded border border-hairline bg-card text-sm text-ink-primary placeholder:text-ink-muted"
        />
        {(value || inputText) && (
          <button
            type="button"
            onClick={clearSelection}
            aria-label={`Clear ${label}`}
            className="absolute right-0.5 min-h-[40px] min-w-[40px] flex items-center justify-center rounded text-ink-muted hover:text-ink-primary cursor-pointer"
          >
            <svg width="16" height="16" viewBox="0 0 16 16" fill="none" aria-hidden="true">
              <path
                d="M4 4L12 12M12 4L4 12"
                stroke="currentColor"
                strokeWidth="1.75"
                strokeLinecap="round"
              />
            </svg>
          </button>
        )}
      </div>

      {open && (
        <div
          id={listboxId}
          role="listbox"
          aria-label={`${label} suggestions`}
          className="absolute z-40 mt-1 w-full max-h-64 overflow-y-auto rounded border border-hairline bg-card"
        >
          {visibleOptions.length === 0 ? (
            <div className="px-3 py-2.5 text-xs text-ink-muted">
              No matching values in current filter slice.
            </div>
          ) : (
            <>
              {visibleOptions.map((opt, idx) => {
                const isActive = idx === activeIndex;
                const isSelected = opt.value === value;
                return (
                  <div
                    key={opt.value}
                    id={`${listboxId}-opt-${idx}`}
                    role="option"
                    aria-selected={isSelected}
                    onMouseDown={(e) => {
                      e.preventDefault();
                      selectOption(opt);
                    }}
                    onMouseEnter={() => setActiveIndex(idx)}
                    className={`px-3 py-2 text-xs cursor-pointer flex items-start justify-between gap-2 border-b border-hairline last:border-b-0 ${
                      isActive
                        ? 'bg-subtle text-ink-primary'
                        : isSelected
                          ? 'bg-subtle/60 text-ink-primary font-medium'
                          : 'text-ink-primary hover:bg-subtle'
                    }`}
                  >
                    <div className="min-w-0">
                      <div className="truncate font-medium">{opt.label}</div>
                      {opt.subtitle && (
                        <div className="truncate text-[11px] text-ink-muted mt-0.5">
                          {opt.subtitle}
                        </div>
                      )}
                    </div>
                    <span className="shrink-0 font-mono-tabular text-[11px] px-1.5 py-0.5 rounded bg-subtle text-ink-secondary">
                      {opt.count.toLocaleString()}
                    </span>
                  </div>
                );
              })}
              {matched.length > maxVisible && (
                <div className="px-3 py-2 text-[11px] text-ink-muted bg-subtle border-t border-hairline">
                  Showing top {maxVisible} of {matched.length.toLocaleString()} matching values. Type to narrow.
                </div>
              )}
            </>
          )}
        </div>
      )}
    </div>
  );
}
