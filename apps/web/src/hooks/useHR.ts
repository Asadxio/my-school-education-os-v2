/**
 * useHR — TanStack Query hooks for the HR module
 *
 * Wraps hrApi functions with standard React Query patterns:
 *  - useQuery  → reads (list/get)
 *  - useMutation → writes (hire, update, terminate, leave ops)
 */
import {
  useQuery,
  useMutation,
  useQueryClient,
  type UseQueryResult,
  type UseMutationResult,
} from '@tanstack/react-query'
import { hrApi } from '../lib/api/hr'
import type {
  Employee,
  LeaveRequest,
  HireEmployeeInput,
  UpdateEmployeeInput,
  CreateLeaveInput,
  UpdateLeaveStatusInput,
} from '../lib/api/hr'

// ─── Query Keys ────────────────────────────────────────────────────────────

export const hrKeys = {
  all: ['hr'] as const,
  employees: () => [...hrKeys.all, 'employees'] as const,
  employee: (id: string) => [...hrKeys.employees(), id] as const,
  leaves: () => [...hrKeys.all, 'leaves'] as const,
}

// ─── Employee Hooks ────────────────────────────────────────────────────────

export function useEmployees(): UseQueryResult<Employee[], Error> {
  return useQuery({
    queryKey: hrKeys.employees(),
    queryFn: async () => {
      const res = await hrApi.listEmployees()
      return res.data ?? []
    },
    staleTime: 2 * 60 * 1000, // 2 min
  })
}

export function useEmployee(id: string): UseQueryResult<Employee | null, Error> {
  return useQuery({
    queryKey: hrKeys.employee(id),
    queryFn: async () => {
      const res = await hrApi.getEmployee(id)
      return res.data ?? null
    },
    enabled: !!id,
  })
}

export function useHireEmployee(): UseMutationResult<
  Employee,
  Error,
  HireEmployeeInput
> {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: async (input: HireEmployeeInput) => {
      const res = await hrApi.hireEmployee(input)
      if (!res.data) throw new Error(res.message || 'Failed to hire employee')
      return res.data
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: hrKeys.employees() })
    },
  })
}

export function useUpdateEmployee(): UseMutationResult<
  Employee,
  Error,
  { id: string; input: UpdateEmployeeInput }
> {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: async ({ id, input }) => {
      const res = await hrApi.updateEmployee(id, input)
      if (!res.data) throw new Error(res.message || 'Failed to update employee')
      return res.data
    },
    onSuccess: (_data, { id }) => {
      qc.invalidateQueries({ queryKey: hrKeys.employees() })
      qc.invalidateQueries({ queryKey: hrKeys.employee(id) })
    },
  })
}

export function useTerminateEmployee(): UseMutationResult<void, Error, string> {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: async (id: string) => {
      await hrApi.terminateEmployee(id)
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: hrKeys.employees() })
    },
  })
}

// ─── Leave Hooks ───────────────────────────────────────────────────────────

export function useLeaves(): UseQueryResult<LeaveRequest[], Error> {
  return useQuery({
    queryKey: hrKeys.leaves(),
    queryFn: async () => {
      const res = await hrApi.listLeaves()
      return res.data ?? []
    },
    staleTime: 60 * 1000,
  })
}

export function useCreateLeave(): UseMutationResult<
  LeaveRequest,
  Error,
  CreateLeaveInput
> {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: async (input: CreateLeaveInput) => {
      const res = await hrApi.createLeave(input)
      if (!res.data) throw new Error(res.message || 'Failed to create leave request')
      return res.data
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: hrKeys.leaves() })
    },
  })
}

export function useUpdateLeaveStatus(): UseMutationResult<
  LeaveRequest,
  Error,
  { id: string; input: UpdateLeaveStatusInput }
> {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: async ({ id, input }) => {
      const res = await hrApi.updateLeaveStatus(id, input)
      if (!res.data) throw new Error(res.message || 'Failed to update leave status')
      return res.data
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: hrKeys.leaves() })
    },
  })
}
