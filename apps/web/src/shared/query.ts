import { queryOptions } from '@tanstack/vue-query'
import { z } from 'zod'
import { request } from './http'
import { staleTime } from './constants/timing'
export function query<T>(path: string, schema: z.ZodType<T>, interval?: number) {
  return queryOptions({
    queryKey: path.split(/[/?]/),
    queryFn: ({ signal }) => request(path, schema, { signal }),
    staleTime,
    refetchInterval: interval,
    retry: false,
  })
}
