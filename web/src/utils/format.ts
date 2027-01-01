import type { ProjectRecord, RawProjectsPayload, TriageOutput } from '../types';

export function formatPhpCompact(value: number): string {
  if (Math.abs(value) >= 1e9) {
    return `PHP ${(value / 1e9).toFixed(2)}B`;
  }
  if (Math.abs(value) >= 1e6) {
    return `PHP ${(value / 1e6).toFixed(2)}M`;
  }
  return `PHP ${value.toLocaleString('en-PH', { maximumFractionDigits: 0 })}`;
}

export function formatPhpExact(value: number): string {
  return `PHP ${value.toLocaleString('en-PH', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })}`;
}

/** "2022-07-01" to "July 2022". */
export function formatMonth(isoDate: string | null): string {
  if (!isoDate) return 'an unknown month';
  return new Date(isoDate).toLocaleDateString('en-US', { month: 'long', year: 'numeric', timeZone: 'UTC' });
}

/** "LAS PIÑAS CITY" to "Las Piñas City". */
export function formatPlace(name: string): string {
  return name.toLowerCase().replace(/(^|[\s(-])\S/g, (match) => match.toUpperCase());
}

export function formatClassLabel(raw: string): string {
  return raw
    .split('_')
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(' / ');
}

export function unpackProjects(payload: RawProjectsPayload): ProjectRecord[] {
  return payload.rows.map((r) => ({
    global_id: String(r[0] ?? ''),
    contract_id: String(r[1] ?? ''),
    infra_year: r[2] === null || r[2] === undefined ? null : Number(r[2]),
    region_key: String(r[3] ?? 'UNKNOWN'),
    province_reported: String(r[4] ?? ''),
    psgc_expected_region_key: r[5] ? String(r[5]) : null,
    municipality_clean: String(r[6] ?? ''),
    project_description: String(r[7] ?? ''),
    type_of_work: String(r[8] ?? ''),
    contractor_clean: String(r[9] ?? ''),
    abc_php: Number(r[10] ?? 0),
    contract_cost_php: Number(r[11] ?? 0),
    budget_variance_pct: Number(r[12] ?? 0),
    has_psgc_region_mismatch: Boolean(r[13]),
    has_missing_municipality: Boolean(r[14]),
  }));
}

const PATTERNS: Record<string, [RegExp, number][]> = {
  dredging_desilting: [
    [/\bdredg\w*\b/, 2.4],
    [/\bdesilt\w*\b/, 2.4],
    [/\bchannel excavation\b/, 2.2],
    [/\bcut-off channel\b/, 2.0],
    [/\bchannelization\b/, 2.0],
    [/\bchannel improvement\b/, 1.8],
    [/\bwaterways?\b/, 1.6],
  ],
  floodwall_revetment: [
    [/\brevetment\b/, 2.0],
    [/\bflood\s?wall\b/, 2.0],
    [/\briver\s?wall\b/, 1.9],
    [/\bsheet\s?piles?\b/, 1.8],
    [/\bsea\s?wall\b/, 1.9],
    [/\bbank protection\b/, 1.7],
  ],
  drainage_pumping: [
    [/\bdrainage\b|\bdrainaige\b/, 2.0],
    [/\bpumping station\b|\bpump station\b/, 2.2],
    [/\bculvert\b|\brcbc\b/, 1.9],
    [/\boutfall\b|\binterceptor\b/, 1.8],
    [/\bstorm drain\b/, 1.9],
    [/\bcanal\b/, 1.5],
  ],
  slope_protection: [
    [/\bslope protection\b/, 2.1],
    [/\bgabions?\b/, 2.0],
    [/\briprap\b/, 1.9],
    [/\bstone masonry\b/, 1.7],
    [/\bretaining wall\b/, 1.7],
    [/\berosion control\b|\brockfall\b/, 1.8],
  ],
  dike_levee: [
    [/\bdikes?\b|\bdykes?\b/, 2.1],
    [/\blevees?\b/, 2.1],
    [/\bembankment\b/, 1.8],
    [/\bsabo dam\b|\bcheck dam\b/, 2.0],
    [/\bearthfill\b|\bspur dike\b/, 1.9],
  ],
};

export function runOfflineTriageClient(input: {
  project_description: string;
  type_of_work: string;
  abc_php: number;
  contract_cost_php: number;
  has_psgc_region_mismatch: boolean;
}): TriageOutput {
  const descLower = input.project_description.toLowerCase();
  const fullText = `${input.project_description} ${input.type_of_work}`.toLowerCase();
  const scores: Record<string, number> = {};
  const signals: Record<string, string[]> = {};

  for (const [cls, rules] of Object.entries(PATTERNS)) {
    const target = cls === 'dredging_desilting' ? descLower : fullText;
    let total = 0;
    const hits: string[] = [];
    for (const [regex, weight] of rules) {
      const m = target.match(regex);
      if (m) {
        total += weight;
        hits.push(m[0]);
      }
    }
    if (total > 0) {
      scores[cls] = total;
      signals[cls] = hits;
    }
  }

  let predicted_class = 'multi_scope_unclear';
  let confidence = 0.68;
  let rationale =
    'No single structural work-type signal found in generic description; routed for review.';
  let matched_signals: string[] = [];

  if ('dredging_desilting' in scores) {
    const pureCanal =
      'drainage_pumping' in scores &&
      descLower.includes('canal') &&
      !descLower.includes('desilt') &&
      !descLower.includes('dredg');
    if (!pureCanal) {
      predicted_class = 'dredging_desilting';
      confidence = Math.min(0.95, 0.82 + 0.04 * signals.dredging_desilting.length);
      rationale = `Matched channel/desilting signals: ${signals.dredging_desilting.join(', ')}`;
      matched_signals = signals.dredging_desilting;
    } else {
      delete scores.dredging_desilting;
    }
  }

  if (predicted_class !== 'dredging_desilting') {
    const active = Object.keys(scores);
    if (active.length === 1) {
      const winner = active[0];
      predicted_class = winner;
      confidence = Math.min(0.96, 0.84 + 0.04 * signals[winner].length);
      rationale = `Single clear structural category (${winner}) via: ${signals[winner].join(', ')}`;
      matched_signals = signals[winner];
    } else if (active.length > 1) {
      predicted_class = 'multi_scope_unclear';
      confidence = 0.74;
      rationale = `Composite multi-scope work spanning ${active.sort().join(', ')}; routed for review.`;
      matched_signals = active.flatMap((c) => signals[c]);
    }
  }

  const escalation_reasons: string[] = [];
  if (confidence < 0.8) escalation_reasons.push('low_confidence (< 0.80)');
  if (input.has_psgc_region_mismatch) escalation_reasons.push('psgc_region_mismatch');
  if (input.abc_php > 0 && input.contract_cost_php > input.abc_php) {
    escalation_reasons.push('cost_exceeds_abc');
  }
  if (input.contract_cost_php >= 100_000_000) {
    escalation_reasons.push('high_value_contract (>= PHP 100M)');
  }

  return {
    predicted_class,
    confidence: Number(confidence.toFixed(4)),
    provider: 'offline_deterministic (static mode)',
    rationale,
    matched_signals,
    needs_human_review: escalation_reasons.length > 0,
    escalation_reasons,
  };
}
