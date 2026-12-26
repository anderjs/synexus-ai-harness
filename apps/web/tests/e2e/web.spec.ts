import { test, expect } from '@playwright/test'
test.beforeEach(async ({ page }) => {
  const repo = {
    id: 'local',
    name: 'sample',
    path: '/sample',
    branch: 'main',
    expected_branch: 'main',
    changes: [],
    error: null,
  }
  const task = {
    id: 't',
    title: 'Improve importer',
    status: 'Ready for AI',
    priority: 'High',
    description: 'Accept empty files.',
  }
  const run = {
    execution_id: 'run-id',
    task_title: task.title,
    task_id: 't',
    status: 'RUNNING',
    execution_mode: 'IMPLEMENT',
    duration_ms: null,
    started_at: '2026-01-01',
    finished_at: null,
    agent_provider: 'codex',
    model: null,
    branch: 'main',
    repository_path: '/sample',
    error_message: null,
    exit_code: null,
    result_summary: {},
  }
  let cfg = {
    model: null,
    reasoning_effort: null,
    timeout_seconds: 1800,
    max_parallel_readers: 3,
    workspace_id: null,
    list_ids: [],
    eligible_status: task.status,
    update_status: false,
    publish_report: false,
  }
  await page.route('**/api/v1/**', async (route) => {
    const key = route.request().url().split('/api/v1/')[1]
    if (route.request().method() === 'PATCH') cfg = route.request().postDataJSON()
    const responses: Record<string, unknown> = {
      health: { status: 'ok' },
      dashboard: { total: 1, successful: 0, failed: 0, active: 0, average_ms: null, available: 1 },
      settings: cfg,
      repositories: [repo],
      tasks: [task],
      'tasks/t': task,
      executions: [],
      'executions/run-id': run,
      'executions/run-id/changes': { existing: [], observed: [], status: {} },
      'tasks/t/run': run,
      'tasks/t/plan': run,
      'executions/run-id/cancel': run,
      'tasks/t/dry-run': { eligible: true, blocked_by_dirty_tree: false },
    }
    await route.fulfill({ json: responses[key] ?? { connected: true, detail: 'Available' } })
  })
  await page.routeWebSocket('**/ws/**', (ws) =>
    ws.send(
      JSON.stringify({
        sequence: 1,
        timestamp: 'now',
        type: 'execution.started',
        payload: { message: 'Started job' },
      }),
    ),
  )
})
test('navigate, filter, inspect and confirm before running', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByRole('heading', { name: 'Dashboard' })).toBeVisible()
  await page.getByLabel('Toggle theme').click()
  await expect(page.locator('html')).not.toHaveClass('dark')
  await page.getByRole('navigation').getByText('Tasks').click()
  const filter = page.getByLabel('Search tasks')
  await filter.fill('unknown')
  await expect(page.getByText('No matching tasks')).toBeVisible()
  await filter.fill('importer')
  await page.getByText('Details', { exact: true }).click()
  await expect(page.getByText(taskDescription())).toBeVisible()
  await page.getByText('Dry run', { exact: true }).click()
  await expect(page.getByText(/Dry run passed/)).toBeVisible()
  await page.getByText('Execute task', { exact: true }).click()
  await expect(page.getByText('Confirm implementation')).toBeVisible()
  await page.getByText('Confirm execution').click()
  await page.getByText('Console', { exact: true }).click()
  await expect(page.getByRole('log')).toContainText('Started job')
  await page.getByText('Cancel execution').click()
  await expect(page.getByText('Cancellation requested')).toBeVisible()
})
function taskDescription() {
  return 'Accept empty files.'
}
test('plan and persist settings', async ({ page }) => {
  await page.goto('/tasks?task=t')
  await page.getByText('Generate plan').click()
  await expect(page).toHaveURL(/executions\/run-id/)
  await page.getByRole('navigation').getByText('Settings').click()
  await page.getByLabel('Timeout (seconds)').fill('900')
  await page.getByText('Save changes').click()
  await expect(page.getByText('Settings saved')).toBeVisible()
  await page.reload()
  await expect(page.getByLabel('Timeout (seconds)')).toHaveValue('900')
})
test('mobile navigation and keyboard search remain usable offline', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await page.route('**/api/v1/health', (r) => r.abort())
  await page.goto('/')
  await page.getByLabel('Toggle navigation').click()
  await expect(page.getByText('API offline', { exact: true })).toBeVisible()
  await page.keyboard.press('Escape')
  await expect(page.getByLabel('Close navigation')).toHaveCount(0)
  await page.keyboard.press('Control+k')
  const field = page.getByLabel('Search commands')
  await expect(field).toBeFocused()
  await field.fill('importer')
  await field.press('Enter')
  await expect(page.getByLabel('Search tasks')).toHaveValue('importer')
})
