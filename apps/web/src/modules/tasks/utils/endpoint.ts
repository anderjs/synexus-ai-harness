export const endpoint = (id: string, action: 'plan' | 'run' | 'dry-run', repository: string) =>
  'tasks/' +
  encodeURIComponent(id) +
  '/' +
  action +
  (repository === 'local' ? '' : '?repository_id=' + encodeURIComponent(repository))
