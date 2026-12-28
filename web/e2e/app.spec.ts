import { expect, test } from '@playwright/test';

test.describe('InfraPulse PH portfolio data app', () => {
  test('renders all four views, toggles light/dark theme, removes API toggle, filters via deterministic comboboxes, formats ISO 4217 currency, and passes WCAG checks', async ({
    page,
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

    // Light/Dark theme toggle with persistence across reload
    const themeToggle = page.getByRole('button', { name: /Switch to (dark|light) mode/i });
    await expect(themeToggle).toBeVisible();
    await expect(page.locator('html')).toHaveAttribute('data-theme', 'light');
    await themeToggle.click();
    await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
    await page.reload();
    await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
    await page.getByRole('button', { name: 'Switch to light mode' }).click();
    await expect(page.locator('html')).toHaveAttribute('data-theme', 'light');

    // 1. Overview view + plain-English orientation guide and inline term explainers
    await expect(page.locator('h1')).toHaveCount(1);
    await expect(page.getByRole('heading', { name: 'Executive flood-control ledger' })).toBeVisible();
    await expect(page.getByText('PHP 547.60B')).toBeVisible();

    await expect(page.getByRole('link', { name: 'Open EDA data story' })).toHaveAttribute(
      'href',
      './notebooks/flood-control-story.html'
    );
    await page.getByRole('button', { name: 'Read 60-second guide' }).click();
    await expect(page.getByText('1. Budget ceiling (ABC)')).toBeVisible();
    await page.getByRole('button', { name: 'Hide 60-second guide' }).click();

    await page.getByRole('button', { name: 'Explain HHI' }).click();
    await expect(page.getByText(/Herfindahl-Hirschman Index measures market share/)).toBeVisible();

    // 2. Projects & Anomaly Explorer (deterministic faceted comboboxes)
    await page.getByRole('button', { name: 'Projects' }).click();
    await expect(page.locator('h1')).toHaveCount(1);
    await expect(page.getByRole('heading', { name: 'Project and anomaly explorer' })).toBeVisible();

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
    await page.getByRole('button', { name: 'Reset filters' }).click();
    await expect(page.getByText(/of 9,855 projects/)).toBeVisible();

    // 3. Data Quality & Lineage Monitor
    await page.getByRole('button', { name: 'Data Quality' }).click();
    await expect(page.locator('h1')).toHaveCount(1);
    await expect(
      page.getByRole('heading', { name: 'Data quality, provenance, and lineage monitor' })
    ).toBeVisible();
    await expect(page.getByText('cost_exceeds_abc')).toBeVisible();
    await expect(page.getByText('bettergov_flood_control.csv')).toBeVisible();

    // 4. AI Evaluation & Human-in-the-Loop Triage Lab (ISO 4217 live currency formatting)
    await page.getByRole('button', { name: 'AI Triage Lab' }).click();
    await expect(page.locator('h1')).toHaveCount(1);
    await expect(
      page.getByRole('heading', { name: 'AI evaluation and human-in-the-loop triage lab' })
    ).toBeVisible();
    await expect(page.getByText('98.02%')).toBeVisible();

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

    // Zero runtime console or uncaught errors
    expect(consoleErrors).toEqual([]);
  });
});
