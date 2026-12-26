import { expect, it } from 'vitest'
import { blockedReason } from '@/modules/tasks/utils/eligibility'
import { endpoint } from '@/modules/tasks/utils/endpoint'
import { changeKind } from '@/modules/executions/utils/details'
import { tasks } from '@/modules/tasks/queries'
it('preserves task invalidation and scopes execution requests', () => {
  expect(tasks('Ready & waiting').queryKey).toEqual(['tasks', 'status=Ready%20%26%20waiting'])
  expect(endpoint('a/b', 'plan', 'local')).toBe('tasks/a%2Fb/plan')
  expect(endpoint('a', 'run', 'repo&b')).toBe('tasks/a/run?repository_id=repo%26b')
})
it('blocks incomplete, dirty and ineligible runs', () => {
  const target = {
    id: 'local',
    name: 'repo',
    path: '/repo',
    branch: 'main',
    expected_branch: 'main',
    changes: [],
    error: null,
  }
  expect(blockedReason(target, 'Ready', undefined, 'Ready')).toContain('Waiting')
  expect(blockedReason({ ...target, changes: ['a'] }, 'Ready', [], 'Ready')).toContain('blocked')
  expect(blockedReason(target, 'Ready', [], 'Closed')).toContain('not eligible')
  expect(blockedReason(target, 'Ready', [], 'ready')).toBe('')
})
it('projects both index and working tree changes', () => {
  expect([' D', '??', 'A ', ' M'].map(changeKind)).toEqual(['Deleted', 'Added', 'Added', 'Modified'])
})
