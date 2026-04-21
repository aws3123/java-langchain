import { test, expect } from '@playwright/test'

test('async task route smoke', async ({ page }) => {
  await page.goto('/tasks/task_mock_1')
  await expect(page.getByText('任务详情')).toBeVisible()
  await expect(page.getByText(/Task ID:/)).toBeVisible()
})
