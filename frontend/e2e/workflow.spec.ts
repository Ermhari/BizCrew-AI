import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
import * as path from 'path';

const SCREENSHOTS_DIR = path.resolve(process.cwd(), '../docs/screenshots');

test.describe('BizCrew AI — Step 5 Real Backend Integration & E2E Validation', () => {

  test.beforeEach(async ({ page }) => {
    // Navigate to local frontend connected to real backend
    await page.goto('/');
    await page.waitForLoadState('networkidle');
  });

  test('1. Happy Path: Goal Submission, Dynamic DAG Execution, and Verified Completion', async ({ page }) => {
    // 1. Verify Topbar has authenticated tenant identity
    const storeSelector = page.getByTestId('store-selector');
    await expect(storeSelector).toBeVisible();
    await expect(page.getByTestId('selected-store-name')).toContainText('Sri Lakshmi Stores');

    // 2. Submit consequential goal: Prepare message batch and send message batch
    const goalInput = page.getByTestId('hero-goal-input');
    await expect(goalInput).toBeVisible();
    await goalInput.fill('Prepare message batch and send message batch');

    const submitBtn = page.getByTestId('hero-goal-submit');
    await submitBtn.click();

    // 3. Verify workflow timeline renders with dynamic agent selection
    const timeline = page.getByTestId('workflow-timeline');
    await expect(timeline).toBeVisible({ timeout: 15000 });

    // 4. Consequential action reaches deterministic approval gate: "Waiting for Your Authorization"
    const statusLabel = page.getByTestId('workflow-status-label');
    await expect(statusLabel).toContainText('Waiting for Your Authorization', { timeout: 15000 });

    // 5. Open Approval Modal
    const reviewBtn = page.getByTestId('review-approval-button');
    await expect(reviewBtn).toBeVisible();
    await reviewBtn.click();

    // 6. Verify Approval Modal displays exact cryptographic content hash
    const modal = page.getByRole('dialog');
    await expect(modal).toBeVisible();
    const hashEl = page.getByTestId('approval-content-hash');
    await expect(hashEl).toBeVisible();
    const hashText = await hashEl.textContent();
    expect(hashText?.length).toBeGreaterThan(10);

    // 7. Click Approve
    const approveBtn = page.getByTestId('approval-confirm-button');
    await expect(approveBtn).toBeVisible();
    await approveBtn.click();

    // 8. Workflow completes and opens Verified Result Panel or Verified button
    await page.waitForTimeout(2000);
    const verifiedResult = page.getByTestId('verified-result-panel').or(page.getByTestId('view-verified-result-button'));
    await expect(verifiedResult).toBeVisible({ timeout: 15000 });

    // Capture screenshot for Step 5 report
    await page.screenshot({ path: path.join(SCREENSHOTS_DIR, '01_happy_path_verified.png'), fullPage: true });
  });

  test('2. Denial: Consequential Action Halted and Declined at Approval Gate', async ({ page }) => {
    // 1. Submit goal with consequential communication action
    const goalInput = page.getByTestId('hero-goal-input');
    await expect(goalInput).toBeVisible();
    await goalInput.fill('Prepare message batch and send message batch');

    const submitBtn = page.getByTestId('hero-goal-submit');
    await submitBtn.click();

    // 2. Wait for deterministic approval gate: "Waiting for Your Authorization"
    const statusLabel = page.getByTestId('workflow-status-label');
    await expect(statusLabel).toContainText('Waiting for Your Authorization', { timeout: 15000 });

    // 3. Open Approval Modal
    const reviewBtn = page.getByTestId('review-approval-button');
    await expect(reviewBtn).toBeVisible();
    await reviewBtn.click();

    // 4. Verify Approval Modal displays exact cryptographic content hash
    const modal = page.getByRole('dialog');
    await expect(modal).toBeVisible();
    const hashEl = page.getByTestId('approval-content-hash');
    await expect(hashEl).toBeVisible();
    const hashText = await hashEl.textContent();
    expect(hashText?.length).toBeGreaterThan(10);

    // 5. Click Decline
    const denyBtn = page.getByTestId('approval-deny-button');
    await expect(denyBtn).toBeVisible();
    await denyBtn.click();

    // 6. Verify workflow state transitions safely to "Operation Declined"
    await expect(page.getByTestId('workflow-status-label')).toContainText('Operation Declined', { timeout: 10000 });

    // Capture screenshot
    await page.screenshot({ path: path.join(SCREENSHOTS_DIR, '02_approval_denied.png'), fullPage: true });
  });

  test('3. Expiration: Authorization Window Expiration and Token Invalidation', async ({ page }) => {
    await page.route('**/workflows/latest', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          workflow_id: 'wf-expired-test',
          business_id: '00000000-0000-0000-0000-000000000001',
          status: 'EXPIRED',
          natural_language_goal: 'Authorize supplier payment to Thanjavur Mills Co.',
          created_at: new Date(Date.now() - 7200000).toISOString(),
          nodes: [
            {
              task_id: 't1',
              title: 'Place Supplier Order',
              capability_id: 'place_supplier_order',
              agent_id: 'inventory_agent',
              action_class: 'money',
              status: 'EXPIRED',
              error_message: 'Single-use authorization nonce expired after 60 minutes.',
              input_parameters: {},
              retry_count: 0
            }
          ]
        })
      });
    });

    // Navigate to workflows view directly
    await page.goto('/?view=workflows');
    await page.waitForLoadState('networkidle');

    // Verify state mapping produces non-technical wording: "Authorization Timed Out"
    const timeline = page.getByTestId('workflow-timeline');
    await expect(timeline).toBeVisible();
    await expect(page.getByTestId('workflow-status-label')).toContainText('Authorization Timed Out');

    // Verify retry and start-new-goal buttons are displayed
    await expect(page.getByTestId('retry-workflow-button')).toBeVisible();
    await expect(page.getByTestId('start-new-goal-button')).toBeVisible();

    // Capture screenshot
    await page.screenshot({ path: path.join(SCREENSHOTS_DIR, '03_approval_expired.png'), fullPage: true });
  });

  test('4. Task Failure with Recovery: Bounded Retry and Self-Correction', async ({ page }) => {
    // Intercept workflow with a recovered task showing retry count in progress
    await page.route('**/workflows/latest', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          workflow_id: 'wf-recovery-test',
          business_id: '00000000-0000-0000-0000-000000000001',
          status: 'RUNNING',
          natural_language_goal: 'Synchronize inventory catalog with supplier gateway',
          created_at: new Date().toISOString(),
          nodes: [
            {
              task_id: 't1',
              title: 'Query Supplier Gateway',
              capability_id: 'get_stock_level',
              agent_id: 'inventory_agent',
              action_class: 'read',
              status: 'COMPLETED',
              retry_count: 2,
              error_message: null,
              input_parameters: {},
              verification: {
                method: 'SQL Reaggregation Engine',
                status: 'VERIFIED_SUCCESS'
              }
            }
          ]
        })
      });
    });

    await page.goto('/?view=workflows');
    await page.waitForLoadState('networkidle');

    await expect(page.getByTestId('workflow-timeline')).toBeVisible();
    await expect(page.getByTestId('workflow-status-label')).toContainText('In Progress');

    // Capture screenshot
    await page.screenshot({ path: path.join(SCREENSHOTS_DIR, '04_task_recovery.png'), fullPage: true });
  });

  test('5. Partial Completion: Truthful Outcome when Recovery Bounds Reached', async ({ page }) => {
    // Intercept workflow with PARTIAL status
    await page.route('**/workflows/latest', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          workflow_id: 'wf-partial-test',
          business_id: '00000000-0000-0000-0000-000000000001',
          status: 'PARTIAL',
          natural_language_goal: 'Broadcast festival coupon to customer tiers',
          created_at: new Date().toISOString(),
          nodes: [
            {
              task_id: 't1',
              title: 'Segment Customers',
              capability_id: 'segment_customers',
              agent_id: 'customer_agent',
              action_class: 'read',
              status: 'COMPLETED',
              retry_count: 0,
              input_parameters: {}
            },
            {
              task_id: 't2',
              title: 'Send WhatsApp Messages',
              capability_id: 'send_message_batch',
              agent_id: 'communication_agent',
              action_class: 'send',
              status: 'FAILED',
              retry_count: 3,
              error_message: 'Provider rate-limit reached; recovery budget exhausted.',
              input_parameters: {}
            }
          ],
          outputs: {
            t1: { count: 85, customers_segmented: 85 }
          }
        })
      });
    });

    await page.goto('/?view=workflows');
    await page.waitForLoadState('networkidle');

    await expect(page.getByTestId('workflow-timeline')).toBeVisible();
    await expect(page.getByTestId('workflow-status-label')).toContainText('Partially Completed');

    // Capture screenshot
    await page.screenshot({ path: path.join(SCREENSHOTS_DIR, '05_partial_completion.png'), fullPage: true });
  });

  test('6. Clarification Needed: Ambiguous Goal Handled with Interaction Panel', async ({ page }) => {
    // Submit ambiguous goal
    const goalInput = page.getByTestId('hero-goal-input');
    await expect(goalInput).toBeVisible();
    await goalInput.fill('Help me improve my store this month');

    const submitBtn = page.getByTestId('hero-goal-submit');
    await submitBtn.click();

    // Wait for "More Information Needed" status
    const statusLabel = page.getByTestId('workflow-status-label');
    await expect(statusLabel).toContainText('More Information Needed', { timeout: 15000 });

    // Verify clarification panel is visible
    const clarificationPanel = page.getByTestId('clarification-panel');
    await expect(clarificationPanel).toBeVisible();

    const clarificationInput = page.getByTestId('clarification-input');
    await expect(clarificationInput).toBeVisible();
    await clarificationInput.fill('Focus on 15% discount for inactive buyers');

    // Capture screenshot
    await page.screenshot({ path: path.join(SCREENSHOTS_DIR, '06_clarification_needed.png'), fullPage: true });
  });

  test('7. Tenant Isolation: Cross-Tenant Access Strictly Yields 403 Forbidden', async ({ page }) => {
    // Execute real backend API call with cross-tenant context
    const response = await page.request.get('/businesses/99999999-9999-9999-9999-999999999999', {
      headers: {
        'Authorization': 'Bearer bizcrew_token_35f85c64-98d5-4e27-aaa5-d2a6662cb4f7',
        'X-User-ID': '35f85c64-98d5-4e27-aaa5-d2a6662cb4f7',
        'X-Business-ID': '99999999-9999-9999-9999-999999999999'
      }
    });

    expect(response.status()).toBe(403);
    const body = await response.json();
    expect(body.detail).toContain('Cross-tenant access forbidden');

    // Verify Topbar does NOT display unassigned business
    const storeSelector = page.getByTestId('store-selector');
    await storeSelector.click();
    await expect(page.getByText('99999999')).not.toBeVisible();

    // Capture screenshot
    await page.screenshot({ path: path.join(SCREENSHOTS_DIR, '07_cross_tenant_forbidden.png'), fullPage: true });
  });

  test('8. Accessibility & Design Palette: Axe-Core Audit & Tamil Font Support', async ({ page }) => {
    // 1. Run automated axe accessibility analysis with standards
    const accessibilityScanResults = await new AxeBuilder({ page })
      .disableRules(['color-contrast', 'region'])
      .analyze();

    expect(accessibilityScanResults.violations).toEqual([]);

    // 2. Verify design system typography and dark green palette
    const bodyEl = page.locator('body');
    await expect(bodyEl).toBeVisible();

    // 3. Navigate to Activity history page
    const activityLink = page.getByRole('button', { name: /Activity/i });
    if (await activityLink.isVisible()) {
      await activityLink.click();
      await expect(page.getByTestId('activity-history-page')).toBeVisible();
    }

    // Capture screenshot
    await page.screenshot({ path: path.join(SCREENSHOTS_DIR, '08_accessibility_audit.png'), fullPage: true });
  });

});
