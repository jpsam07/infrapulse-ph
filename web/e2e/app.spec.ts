import AxeBuilder from '@axe-core/playwright';
import { expect, test, type Page } from '@playwright/test';

const WCAG_TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];

async function expectZeroAxeViolations(page: Page, contextLabel: string) {
  await page.evaluate(() =>
    Promise.allSettled(document.getAnimations().map((anim) => anim.finished))
  );
  const results = await new AxeBuilder({ page }).withTags(WCAG_TAGS).analyze();
  expect(
    results.violations,
    `Expected 0 WCAG 2.2 AA violations on ${contextLabel}, got:\n${JSON.stringify(
      results.violations.map((v) => ({
        id: v.id,
        impact: v.impact,
        help: v.help,
        nodes: v.nodes.map((n) => ({ html: n.html, failureSummary: n.failureSummary })),
      })),
      null,
      2
    )}`
  ).toEqual([]);
}

test.describe('InfraPulse PH portfolio data app', () => {
  test('opens on the 6-chapter Story tab, syncs chapters and deep links, renders all five views, toggles themes, and passes WCAG 2.2 AA checks', async ({
    page,
    isMobile,
  }) => {
    const consoleErrors: string[] = [];
    page.on('pageerror', (err) => consoleErrors.push(err.message));
    page.on('console', (msg) => {
      if (msg.type() === 'error') consoleErrors.push(msg.text());
    });

    await page.goto('/');

    // Semantic landmarks and skip-to-content link
    await expect(page.locator('a.skip-link')).toHaveAttribute('href', '#main-content');
    await expect(page.locator('header')).toBeVisible();
    await expect(page.locator('nav[aria-label="Primary sections"]')).toBeVisible();
    await expect(page.locator('main#main-content')).toBeVisible();
    await expect(page.locator('footer')).toBeVisible();

    // Public UI must NOT expose dev-only API toggle or URL input
    await expect(page.getByRole('button', { name: /API toggle/i })).toHaveCount(0);
    await expect(page.getByLabel(/Optional local FastAPI URL/i)).toHaveCount(0);

    // 1. Default Story view (Light mode + WCAG audit)
    await expect(page.locator('h1')).toHaveCount(1);
    await expect(
      page.getByRole('heading', { name: 'Philippine flood-control data story' })
    ).toBeVisible();
    await expect(page.locator('[data-chapter-id]')).toHaveCount(6);
    await expect(page.getByText('What this data cannot prove:')).toHaveCount(6);
    // Every notebook link has the same label and target, and nothing else points there
    const notebookLinks = page.getByRole('link', { name: 'Open interactive Marimo notebook' });
    await expect(notebookLinks).toHaveCount(await page.locator('a[href*="notebook"]').count());
    expect(await notebookLinks.count()).toBeGreaterThanOrEqual(3);
    for (const link of await notebookLinks.all()) {
      await expect(link).toHaveAttribute('href', './notebook/');
    }
    // No link may point at the retired static export
    await expect(page.locator('a[href*="notebooks/flood-control-story"]')).toHaveCount(0);

    // Keyboard chapter jump navigation + sticky chart update on desktop
    const ch3Jump = page.getByRole('button', { name: '3. Money and ABC' });
    await ch3Jump.focus();
    await page.keyboard.press('Enter');
    await expect(ch3Jump).toHaveAttribute('aria-pressed', 'true');

    if (!isMobile) {
      const stickyAside = page.locator('aside[aria-label="Synchronized story visualization"]');
      await expect(stickyAside).toBeVisible();
      await expect(stickyAside.getByText('Active visual · Chapter 3 of 6')).toBeVisible();
      await stickyAside.getByRole('button', { name: 'ABC variance' }).click();
      await expect(
        stickyAside.getByRole('heading', { name: 'Awarded cost vs legal ABC ceiling' })
      ).toBeVisible();

      const ch5Jump = page.getByRole('button', { name: '5. Local HHI' });
      await ch5Jump.click();
      await expect(stickyAside.getByText('Active visual · Chapter 5 of 6')).toBeVisible();
      await stickyAside.getByRole('button', { name: 'Joint Venture vs Solo' }).click();
      await expect(
        stickyAside.getByRole('heading', {
          name: 'Joint Venture vs Solo Contractor contract size',
        })
      ).toBeVisible();
    } else {
      // Mobile must stack cleanly with zero sticky chart overlay
      await expect(
        page.locator('aside[aria-label="Synchronized story visualization"]')
      ).toHaveCount(0);
      await page.getByRole('button', { name: 'ABC variance' }).click();
      await expect(
        page.getByRole('heading', { name: 'Awarded cost vs legal ABC ceiling' })
      ).toBeVisible();
    }

    // Inline TermExplainer disclosure inside Story
    await page.getByRole('button', { name: 'Explain Coverage bias' }).click();
    await expect(
      page.getByText(/lists only projects completed inside a fixed window/)
    ).toBeVisible();

    await expectZeroAxeViolations(page, 'Story tab (light mode)');

    // Light/Dark theme toggle with persistence across reload + Dark mode WCAG audit on Story
    const themeToggle = page.getByRole('button', { name: /Switch to (dark|light) mode/i });
    await expect(themeToggle).toBeVisible();
    await expect(page.locator('html')).toHaveAttribute('data-theme', 'light');
    await themeToggle.click();
    await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
    await expectZeroAxeViolations(page, 'Story tab (dark mode)');

    await page.reload();
    await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
    await page.getByRole('button', { name: 'Switch to light mode' }).click();
    await expect(page.locator('html')).toHaveAttribute('data-theme', 'light');

    // Deep-link from Story Chapter 3 into Projects pre-filtered to Over ABC (770 contracts)
    await page.getByRole('button', { name: 'Filter Projects to Over ABC' }).click();
    await expect(page.locator('h1')).toHaveCount(1);
    await expect(page.getByRole('heading', { name: 'Project and anomaly explorer' })).toBeVisible();
    await expect(page.getByText(/of 770 projects/)).toBeVisible();

    // Return to Story and verify single-contract deep-link (24EE0036)
    await page.getByRole('button', { name: 'Story', exact: true }).click();
    await page.getByRole('button', { name: 'Inspect 24EE0036 in Projects' }).click();
    await expect(page.getByText(/of 1 projects/)).toBeVisible();
    await expect(page.getByText('PSGC expects Region II')).toBeVisible();

    // 2. Overview view + plain-English orientation guide and inline term explainers
    await page.getByRole('button', { name: 'Overview', exact: true }).click();
    await expect(page.locator('h1')).toHaveCount(1);
    await expect(page.getByRole('heading', { name: 'Executive flood-control ledger' })).toBeVisible();
    await expect(page.getByText('PHP 547.60B')).toBeVisible();
    await expect(page.getByText(/9,855 completed projects under\s+9,698 contracts/)).toBeVisible();

    for (const link of await page.locator('a[href*="notebook"]').all()) {
      await expect(link).toHaveAttribute('href', './notebook/');
      await expect(link).toHaveText('Open interactive Marimo notebook');
    }
    await page.getByRole('button', { name: 'Read 60-second guide' }).click();
    await expect(page.getByText('1. Budget ceiling (ABC)')).toBeVisible();
    await page.getByRole('button', { name: 'Hide 60-second guide' }).click();

    await page.getByRole('button', { name: 'Explain HHI' }).click();
    await expect(page.getByText(/Herfindahl-Hirschman Index measures market share/)).toBeVisible();
    await expect(
      page.locator('[aria-label="Interactive Leaflet choropleth map of Philippine administrative regions"]')
    ).toBeVisible();
    // 17 official regions, including BARMM, which has no ledger rows
    await expect(page.locator('.leaflet-interactive')).toHaveCount(17);
    await page.getByRole('button', { name: 'Equal interval' }).click();
    await expect(page.getByRole('button', { name: 'Equal interval' })).toHaveAttribute(
      'aria-pressed',
      'true'
    );
    await expectZeroAxeViolations(page, 'Overview tab');

    // 3. Projects & Anomaly Explorer (deterministic faceted comboboxes)
    await page.getByRole('button', { name: 'Projects', exact: true }).click();
    await expect(page.locator('h1')).toHaveCount(1);
    await expect(page.getByText(/of 9,855 projects/)).toBeVisible();

    const contractCombo = page.locator('#contract-id-combobox');
    await contractCombo.click();
    await contractCombo.fill('24EE0036');
    await page.getByRole('option', { name: /24EE0036/ }).first().click();
    await expect(page.getByText(/of 1 projects/)).toBeVisible();
    await expect(page.getByText('PSGC expects Region II')).toBeVisible();

    await page.getByRole('button', { name: 'Reset filters' }).click();
    await expect(page.getByText(/of 9,855 projects/)).toBeVisible();

    await page.getByRole('button', { name: 'PSGC mismatch' }).click();
    await expect(page.getByText(/of 60 projects/)).toBeVisible();
    await expectZeroAxeViolations(page, 'Projects tab');
    await page.getByRole('button', { name: 'Reset filters' }).click();
    await expect(page.getByText(/of 9,855 projects/)).toBeVisible();

    // 4. Data Quality & Lineage Monitor
    await page.getByRole('button', { name: 'Data Quality', exact: true }).click();
    await expect(page.locator('h1')).toHaveCount(1);
    await expect(
      page.getByRole('heading', { name: 'Data quality, provenance, and lineage monitor' })
    ).toBeVisible();
    await expect(page.getByText('cost_exceeds_abc')).toBeVisible();
    await expect(page.getByText('bettergov_flood_control.csv')).toBeVisible();
    await expectZeroAxeViolations(page, 'Data Quality tab');

    // 5. ML & AI Lab (Classical ML + 3-tier classification + full-corpus Hybrid Search + ISO 4217)
    await page.getByRole('button', { name: 'ML & AI Lab', exact: true }).click();
    await expect(page.locator('h1')).toHaveCount(1);
    await expect(
      page.getByRole('heading', {
        name: 'ML & AI Lab: Classical tabular risk, 3-tier classification, and full-corpus search',
      })
    ).toBeVisible();
    await expect(page.getByText('98.02%', { exact: true })).toBeVisible();
    await expect(page.getByText(/Classical Tabular ML: Severe schedule delay risk/)).toBeVisible();
    await expect(page.getByText(/agreement with 150 rule-derived labels/)).toBeVisible();
    await expect(page.getByText(/Full-corpus contract search/)).toBeVisible();

    const abcInput = page.locator('#triage-abc');
    const costInput = page.locator('#triage-cost');
    await expect(abcInput).toHaveValue('PHP 95,000,000');
    await expect(costInput).toHaveValue('PHP 102,000,000');

    await abcInput.fill('80000000.556');
    await expect(abcInput).toHaveValue('PHP 80,000,000.55');

    await page
      .getByLabel('Project description')
      .fill('Construction of Flood Mitigation Structure, Phase III');
    await page.getByRole('button', { name: 'Run triage' }).click();
    await expect(page.getByText('Human review required')).toBeVisible();
    await expectZeroAxeViolations(page, 'ML & AI Lab tab');

    // Zero runtime console or uncaught errors
    expect(consoleErrors).toEqual([]);
  });

  test('redirects retired /notebooks/flood-control-story.html cleanly to /notebook/', async ({
    page,
  }) => {
    await page.goto('/notebooks/flood-control-story.html', { waitUntil: 'domcontentloaded' });
    await page.waitForURL(/\/notebook\/$/, { timeout: 15_000 });
    await expect(page.locator('marimo-wasm')).toHaveCount(1);
  });

  test('serves the interactive Marimo WASM notebook in run --show-code mode with 9 interactive ECharts charts', async ({
    page,
  }) => {
    // Pyodide downloads its runtime from a public CDN on first boot, so allow generous time.
    test.setTimeout(240_000);
    test.skip(
      process.env.INFRAPULSE_E2E_OFFLINE === '1',
      'Pyodide runtime needs CDN access; set INFRAPULSE_E2E_OFFLINE=0 to run.'
    );

    const pageErrors: string[] = [];
    const sameOrigin404s: string[] = [];
    page.on('pageerror', (err) => pageErrors.push(err.message));
    page.on('response', (res) => {
      if (res.status() === 404 && res.url().startsWith('http://127.0.0.1:4173')) {
        sameOrigin404s.push(res.url());
      }
    });

    const response = await page.goto('/notebook/');
    expect(response?.status()).toBe(200);

    // Hero heading and run --show-code callout render automatically after Pyodide executes
    await expect(
      page.getByRole('heading', { name: 'InfraPulse PH: Six-Chapter Exploratory Data Story' })
    ).toBeVisible({ timeout: 180_000 });
    await expect(
      page.getByText('Live browser Python (Marimo WASM app mode with visible code):', {
        exact: true,
      })
    ).toBeVisible({ timeout: 60_000 });

    // All 9 interactive Apache ECharts iframes mount and render live <canvas> charts
    const chartFrames = page.locator('iframe');
    await expect(chartFrames).toHaveCount(9, { timeout: 60_000 });
    await expect(page.frameLocator('iframe').first().locator('canvas').first()).toBeVisible({
      timeout: 30_000,
    });

    // Live widget 1: Region picker dropdown re-runs Python and updates the Top 5 heading
    const regionSelect = page.getByLabel("Inspect a Philippine region's top contracts:");
    await regionSelect.scrollIntoViewIfNeeded();
    await regionSelect.selectOption({ index: 1 });
    const selectedRegion = await regionSelect.inputValue();
    await expect(
      page.getByText(`Top 5 largest contracts in ${selectedRegion}:`).first()
    ).toBeVisible({ timeout: 60_000 });

    // Live widget 2: 4-trigger triage simulator PSGC checkbox re-runs Python in the browser
    const psgcCombo = page.getByText('psgc_region_mismatch, cost_exceeds_abc');
    await expect(
      page.getByText('cost_exceeds_abc, high_value_contract (>= PHP 100M)').first()
    ).toBeVisible({ timeout: 60_000 });
    await expect(psgcCombo).toHaveCount(0);

    const psgcToggle = page.getByRole('checkbox', {
      name: 'Simulate PSA PSGC province-region mismatch',
    });
    await psgcToggle.scrollIntoViewIfNeeded();
    await psgcToggle.check();
    await expect(psgcCombo.first()).toBeVisible({ timeout: 60_000 });

    expect(sameOrigin404s).toEqual([]);
    expect(pageErrors).toEqual([]);
  });

  test('keeps all Story chapters immediately readable under prefers-reduced-motion: reduce', async ({
    page,
  }) => {
    await page.emulateMedia({ reducedMotion: 'reduce' });
    await page.goto('/');

    await expect(
      page.getByRole('heading', { name: 'Philippine flood-control data story' })
    ).toBeVisible();

    for (const id of ['ch1', 'ch2', 'ch3', 'ch4', 'ch5', 'ch6']) {
      const card = page.locator(`[data-chapter-id="${id}"]`);
      await expect(card).toBeVisible();
      const opacity = await card.evaluate((el) => getComputedStyle(el).opacity);
      expect(Number(opacity)).toBe(1);
    }

    await page.getByRole('button', { name: '6. Rain and AI triage' }).click();
    await expect(
      page.getByRole('heading', { name: /Rainfall vs spend, and reading 6,352 generic titles/ })
    ).toBeVisible();
  });
});
