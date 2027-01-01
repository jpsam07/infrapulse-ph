import type { RefreshRecord } from '../types';

const STALE_AFTER_DAYS = 14; // Two missed weekly checks
const DAY_MS = 86_400_000;

interface DataDatesProps {
  sourceLastEdited: string | null;
  refresh: RefreshRecord | null;
}

export function DataDates({ sourceLastEdited, refresh }: DataDatesProps) {
  const dates = [
    { label: 'Ledger source last edited', value: sourceLastEdited },
    { label: 'Last checked', value: refresh?.last_checked_at_utc },
    { label: 'Last published', value: refresh?.last_published_at_utc },
  ];
  const isStale =
    refresh !== null &&
    Date.now() - Date.parse(refresh.last_checked_at_utc) > STALE_AFTER_DAYS * DAY_MS;

  return (
    <section aria-label="Data dates" className="mb-4 space-y-3">
      <dl className="flex flex-wrap gap-x-6 gap-y-1 text-xs">
        {dates.map(({ label, value }) => (
          <div key={label} className="flex gap-1.5">
            <dt className="text-ink-secondary">{label}</dt>
            <dd className="font-mono-tabular text-ink-primary">{value?.slice(0, 10) ?? 'unknown'}</dd>
          </div>
        ))}
      </dl>
      {isStale && (
        <p role="status" className="p-3 rounded border border-warn-ink bg-warn-bg text-warn-ink text-sm">
          This data may be out of date. The weekly check for new source data last ran more than{' '}
          {STALE_AFTER_DAYS} days ago.
        </p>
      )}
    </section>
  );
}
