/**
 * HR API Service
 * Endpoint base: /api/v1/hr/*
 *
 * Covers:
 *  - Employees  (list, get, hire, update, terminate)
 *  - Leave requests (list, create, approve/reject) — proxied through HR service
 *  - Payroll summary (derived from employee salaries)
 */
import { enterpriseFetch } from '../api-client'
import type { ApiResponse } from './types'

// ─── Domain Types ──────────────────────────────────────────────────────────

export type EmployeeStatus = 'ACTIVE' | 'INACTIVE' | 'ON_LEAVE'

export interface Employee {
  id: string
  first_name: string
  last_name: string
  email: string
  designation: string
  department: string
  status: EmployeeStatus
  /** Monthly salary in USD – returned by extended API */
  salary?: number
  join_date?: string
}

export type LeaveStatus = 'PENDING' | 'APPROVED' | 'REJECTED'

export interface LeaveRequest {
  id: string
  employee_id: string
  employee_name: string
  leave_type: string
  start_date: string
  end_date: string
  status: LeaveStatus
  reason?: string
}

// ─── Input Types ───────────────────────────────────────────────────────────

export interface HireEmployeeInput {
  first_name: string
  last_name: string
  email: string
  department: string
  designation: string
  salary?: number
  join_date?: string
}

export interface UpdateEmployeeInput {
  first_name?: string
  last_name?: string
  email?: string
  department?: string
  designation?: string
  status?: EmployeeStatus
}

export interface CreateLeaveInput {
  employee_id: string
  leave_type: string
  start_date: string
  end_date: string
  reason?: string
}

export interface UpdateLeaveStatusInput {
  status: 'APPROVED' | 'REJECTED'
}

// ─── API Functions ─────────────────────────────────────────────────────────

export const hrApi = {
  // ── Employees ──────────────────────────────────────────────
  listEmployees: (): Promise<ApiResponse<Employee[]>> =>
    enterpriseFetch<Employee[]>('/api/v1/hr/employees'),

  getEmployee: (id: string): Promise<ApiResponse<Employee>> =>
    enterpriseFetch<Employee>(`/api/v1/hr/employees/${id}`),

  hireEmployee: (input: HireEmployeeInput): Promise<ApiResponse<Employee>> =>
    enterpriseFetch<Employee>('/api/v1/hr/employees', {
      method: 'POST',
      body: JSON.stringify(input),
    }),

  updateEmployee: (
    id: string,
    input: UpdateEmployeeInput
  ): Promise<ApiResponse<Employee>> =>
    enterpriseFetch<Employee>(`/api/v1/hr/employees/${id}`, {
      method: 'PUT',
      body: JSON.stringify(input),
    }),

  terminateEmployee: (id: string): Promise<ApiResponse<{ status: string }>> =>
    enterpriseFetch<{ status: string }>(`/api/v1/hr/employees/${id}`, {
      method: 'DELETE',
    }),

  // ── Leave Requests ─────────────────────────────────────────
  listLeaves: (): Promise<ApiResponse<LeaveRequest[]>> =>
    enterpriseFetch<LeaveRequest[]>('/api/v1/hr/leaves'),

  createLeave: (input: CreateLeaveInput): Promise<ApiResponse<LeaveRequest>> =>
    enterpriseFetch<LeaveRequest>('/api/v1/hr/leaves', {
      method: 'POST',
      body: JSON.stringify(input),
    }),

  updateLeaveStatus: (
    id: string,
    input: UpdateLeaveStatusInput
  ): Promise<ApiResponse<LeaveRequest>> =>
    enterpriseFetch<LeaveRequest>(`/api/v1/hr/leaves/${id}/status`, {
      method: 'PATCH',
      body: JSON.stringify(input),
    }),
}
