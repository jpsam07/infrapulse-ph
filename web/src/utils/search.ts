import type { HybridSearchHit, ProjectRecord } from '../types';

// Same Okapi BM25 parameters and ContractID boost as score_bm25 in src/infrapulse/search.py.
const K1 = 1.5;
const B = 0.75;
const CONTRACT_ID_BOOST = 5;

interface SearchIndex {
  termCounts: Map<string, number>[];
  lengths: number[];
  averageLength: number;
}

const indexCache = new WeakMap<ProjectRecord[], SearchIndex>();

function tokenize(text: string): string[] {
  return text.toLowerCase().match(/[a-z0-9]+/g) ?? [];
}

function getIndex(projects: ProjectRecord[]): SearchIndex {
  const cached = indexCache.get(projects);
  if (cached) return cached;
  const termCounts: Map<string, number>[] = [];
  const lengths: number[] = [];
  for (const p of projects) {
    const tokens = tokenize(
      `${p.contract_id} ${p.project_description} ${p.type_of_work} ${p.region_key} ${p.province_reported} ${p.municipality_clean} ${p.contractor_clean}`
    );
    const counts = new Map<string, number>();
    for (const token of tokens) counts.set(token, (counts.get(token) ?? 0) + 1);
    termCounts.push(counts);
    lengths.push(tokens.length);
  }
  const averageLength = lengths.reduce((sum, n) => sum + n, 0) / Math.max(lengths.length, 1);
  const index = { termCounts, lengths, averageLength };
  indexCache.set(projects, index);
  return index;
}

export function runClientSearch(
  query: string,
  projects: ProjectRecord[],
  limit = 8
): HybridSearchHit[] {
  const queryTokens = tokenize(query);
  if (queryTokens.length === 0 || projects.length === 0) return [];
  const { termCounts, lengths, averageLength } = getIndex(projects);

  const idf = new Map<string, number>();
  for (const term of new Set(queryTokens)) {
    const docFreq = termCounts.reduce((n, counts) => n + (counts.has(term) ? 1 : 0), 0);
    idf.set(term, Math.log(1 + (projects.length - docFreq + 0.5) / (docFreq + 0.5)));
  }

  const scored: { project: ProjectRecord; score: number }[] = [];
  projects.forEach((project, i) => {
    let score = 0;
    for (const term of queryTokens) {
      const freq = termCounts[i].get(term) ?? 0;
      if (freq === 0) continue;
      const denominator = freq + K1 * (1 - B + B * (lengths[i] / averageLength));
      score += ((idf.get(term) ?? 0) * freq * (K1 + 1)) / denominator;
    }
    if (idf.has(project.contract_id.toLowerCase())) score += CONTRACT_ID_BOOST;
    if (score > 0) scored.push({ project, score });
  });
  scored.sort(
    (a, b) => b.score - a.score || a.project.contract_id.localeCompare(b.project.contract_id)
  );

  // Multi-component contracts have one row per component; keep the best row per ContractID.
  const hits: HybridSearchHit[] = [];
  const seen = new Set<string>();
  for (const { project: p, score } of scored) {
    if (seen.has(p.contract_id)) continue;
    seen.add(p.contract_id);
    hits.push({
      contract_id: p.contract_id,
      region_key: p.region_key,
      province_reported: p.province_reported,
      municipality_clean: p.municipality_clean,
      project_description: p.project_description,
      type_of_work: p.type_of_work,
      contractor_clean: p.contractor_clean,
      infra_year: p.infra_year,
      contract_cost_php: p.contract_cost_php,
      rrf_score: 0,
      bm25_score: Number(score.toFixed(4)),
      bm25_rank: hits.length + 1,
      dense_score: 0,
      dense_rank: null,
    });
    if (hits.length === limit) break;
  }
  return hits;
}
