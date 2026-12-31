import type { HybridSearchHit, ProjectRecord } from '../types';

const CONCEPT_MAP: Record<string, string[]> = {
  concept_revetment: [
    'revetment',
    'slope',
    'stabilization',
    'protection',
    'riprap',
    'gabion',
    'masonry',
    'sheet',
    'pile',
    'bank',
    'erosion',
  ],
  concept_dike: [
    'dike',
    'dyke',
    'levee',
    'floodwall',
    'flood',
    'wall',
    'riverwall',
    'embankment',
    'retaining',
  ],
  concept_drainage: [
    'drainage',
    'canal',
    'culvert',
    'outfall',
    'estero',
    'sewer',
    'storm',
    'conduit',
    'waterway',
  ],
  concept_pumping: ['pumping', 'pump', 'floodgate', 'sluice', 'gate', 'station', 'detention', 'basin'],
  concept_dredging: ['dredging', 'desilting', 'desiltation', 'clearing', 'channel', 'riverbed', 'deepening'],
};

function tokenize(text: string): string[] {
  return text.toLowerCase().match(/[a-z0-9]+/g) ?? [];
}

function expandConcepts(tokens: Set<string>): Map<string, number> {
  const vec = new Map<string, number>();
  for (const tok of tokens) {
    vec.set(`w:${tok}`, (vec.get(`w:${tok}`) ?? 0) + 1);
  }
  for (const [concept, keywords] of Object.entries(CONCEPT_MAP)) {
    let hits = 0;
    for (const kw of keywords) {
      if (tokens.has(kw)) hits += 1;
    }
    if (hits > 0) {
      vec.set(concept, Math.min(hits, 3) * 1.6);
    }
  }
  return vec;
}

function cosine(a: Map<string, number>, b: Map<string, number>): number {
  let dot = 0;
  let na = 0;
  let nb = 0;
  for (const [k, v] of a.entries()) {
    na += v * v;
    const bv = b.get(k);
    if (bv !== undefined) dot += v * bv;
  }
  for (const v of b.values()) nb += v * v;
  if (na === 0 || nb === 0) return 0;
  return dot / (Math.sqrt(na) * Math.sqrt(nb));
}

export function runClientHybridSearch(
  query: string,
  projects: ProjectRecord[],
  limit = 8,
  rrfK = 60
): HybridSearchHit[] {
  const qTokens = tokenize(query);
  if (qTokens.length === 0 || projects.length === 0) return [];
  const qSet = new Set(qTokens);
  const qVec = expandConcepts(qSet);
  const qNorm = query.trim().toLowerCase();

  const bm25Raw: { idx: number; score: number }[] = [];
  const denseRaw: { idx: number; score: number }[] = [];

  for (let i = 0; i < projects.length; i += 1) {
    const p = projects[i];
    const searchable = `${p.contract_id} ${p.project_description} ${p.type_of_work} ${p.region_key} ${p.province_reported} ${p.municipality_clean} ${p.contractor_clean}`;
    const toks = tokenize(searchable);
    const tokSet = new Set(toks);

    let lex = 0;
    for (const qt of qTokens) {
      if (tokSet.has(qt)) lex += 1;
    }
    if (p.contract_id.toLowerCase() === qNorm || qSet.has(p.contract_id.toLowerCase())) {
      lex += 5;
    }
    if (lex > 0) bm25Raw.push({ idx: i, score: lex });

    const dScore = cosine(qVec, expandConcepts(tokSet));
    if (dScore > 0.05) denseRaw.push({ idx: i, score: dScore });
  }

  bm25Raw.sort((a, b) => b.score - a.score);
  denseRaw.sort((a, b) => b.score - a.score);

  const bm25Ranks = new Map<number, { rank: number; score: number }>();
  bm25Raw.slice(0, 200).forEach((entry, pos) => {
    bm25Ranks.set(entry.idx, { rank: pos + 1, score: entry.score });
  });
  const denseRanks = new Map<number, { rank: number; score: number }>();
  denseRaw.slice(0, 200).forEach((entry, pos) => {
    denseRanks.set(entry.idx, { rank: pos + 1, score: entry.score });
  });

  const candidateIdxs = new Set<number>([...bm25Ranks.keys(), ...denseRanks.keys()]);
  const fused: HybridSearchHit[] = [];

  for (const idx of candidateIdxs) {
    const p = projects[idx];
    const b = bm25Ranks.get(idx);
    const d = denseRanks.get(idx);
    const rrf = (b ? 1 / (rrfK + b.rank) : 0) + (d ? 1 / (rrfK + d.rank) : 0);
    fused.push({
      contract_id: p.contract_id,
      region_key: p.region_key,
      province_reported: p.province_reported,
      municipality_clean: p.municipality_clean,
      project_description: p.project_description,
      type_of_work: p.type_of_work,
      contractor_clean: p.contractor_clean,
      infra_year: p.infra_year,
      contract_cost_php: p.contract_cost_php,
      rrf_score: Number(rrf.toFixed(6)),
      bm25_score: Number((b?.score ?? 0).toFixed(4)),
      bm25_rank: b?.rank ?? null,
      dense_score: Number((d?.score ?? 0).toFixed(4)),
      dense_rank: d?.rank ?? null,
    });
  }

  fused.sort((a, b) => b.rrf_score - a.rrf_score || b.bm25_score - a.bm25_score);
  return fused.slice(0, limit);
}
