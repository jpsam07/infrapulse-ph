import { expect, test } from '@playwright/test';

test.describe('InfraPulse PH portfolio data app', () => {
  test('renders all four civic-ledger views, filters 9,855 projects, runs AI triage, and passes WCAG landmark checks', async ({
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

    // 1. Overview view
    await expect(page.locator('h1')).toHaveCount(1);
    await expect(page.getByRole('heading', { name: 'Executive flood-control ledger' })).toBeVisible();
    await expect(page.getByText('PHP 547.60B')).toBeVisible();

    // 2. Projects & Anomaly Explorer
    await page.getByRole('button', { name: 'Projects' }).click();
    await expect(page.locator('h1')).toHaveCount(1);
    await expect(page.getByRole('heading', { name: 'Project and anomaly explorer' })).toBeVisible();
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

    // 4. AI Evaluation & Human-in-the-Loop Triage Lab
    await page.getByRole('button', { name: 'AI Triage Lab' }).click();
    await expect(page.locator('h1')).toHaveCount(1);
    await expect(
      page.getByRole('heading', { name: 'AI evaluation and human-in-the-loop triage lab' })
    ).toBeVisible();
    await expect(page.getByText('98.02%')).toBeVisible();

    await page.getByLabel('Project description').fill('Construction of Flood Mitigation Structure, Phase III');
    await page.getByRole('button', { name: 'Run triage' }).click();
    await expect(page.getByText('Human review required')).toBeVisible();

    // Zero runtime console or uncaught errors
    expect(consoleErrors).toEqual([]);
  });
});
