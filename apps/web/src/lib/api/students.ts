/**
 * Students API Service
 * Endpoint base: /api/v1/students/*
 */
import { enterpriseFetch } from '../api-client'
import type { ApiResponse, PaginatedResponse, ListParams } from './types'

// ─── Domain Types ─────────────────────────────────────────────

export type StudentStatus = 'ACTIVE' | 'INACTIVE' | 'ARCHIVED' | 'GRADUATED' | 'SUSPENDED'
export type Gender = 'MALE' | 'FEMALE' | 'OTHER' | 'PREFER_NOT_TO_SAY'

export interface Student {
  id: string
  tenant_id: string
  admission_number: string | null
  roll_number: string | null
  first_name: string | null
  last_name: string | null
  gender: Gender | null
  phone: string | null
  program_name: string | null
  section_id: string | null
  status: StudentStatus
  created_at: string
}

export interface Guardian {
  guardian_id: string
  first_name: string
  last_name: string
  relationship: string
  is_primary: boolean
  phone?: string
  email?: string
}

export interface EmergencyContact {
  id: string
  name: string
  relationship: string
  phone: string
}

export interface StudentSearchResponse extends PaginatedResponse<Student> {}

export interface CreateStudentInput {
  admission_number?: string
  roll_number?: string
  first_name?: string
  last_name?: string
  gender?: Gender
  phone?: string
  program_name?: string
  section_id?: string
  status?: StudentStatus
}

// ─── API Functions ────────────────────────────────────────────

export const studentsApi = {
  /** List/search students with optional filters */
  search: (params: ListParams = {}): Promise<ApiResponse<StudentSearchResponse>> => {
    const query = new URLSearchParams()
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== '') query.set(k, String(v))
    })
    const qs = query.toString() ? `?${query.toString()}` : ''
    return enterpriseFetch<StudentSearchResponse>(`/api/v1/students${qs}`)
  },

  /** Get a single student by ID */
  getById: (id: string): Promise<ApiResponse<Student>> =>
    enterpriseFetch<Student>(`/api/v1/students/${id}`),

  /** Create a new student */
  create: (input: CreateStudentInput): Promise<ApiResponse<Student>> =>
    enterpriseFetch<Student>('/api/v1/students', {
      method: 'POST',
      body: JSON.stringify(input),
    }),

  /** Update a student */
  update: (id: string, input: Partial<CreateStudentInput>): Promise<ApiResponse<Student>> =>
    enterpriseFetch<Student>(`/api/v1/students/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(input),
    }),

  /** Lifecycle actions */
  archive: (id: string): Promise<ApiResponse<Student>> =>
    enterpriseFetch<Student>(`/api/v1/students/${id}/archive`, { method: 'POST' }),

  restore: (id: string): Promise<ApiResponse<Student>> =>
    enterpriseFetch<Student>(`/api/v1/students/${id}/restore`, { method: 'POST' }),

  suspend: (id: string): Promise<ApiResponse<Student>> =>
    enterpriseFetch<Student>(`/api/v1/students/${id}/suspend`, { method: 'POST' }),

  reactivate: (id: string): Promise<ApiResponse<Student>> =>
    enterpriseFetch<Student>(`/api/v1/students/${id}/reactivate`, { method: 'POST' }),

  /** Guardian management */
  getGuardians: (studentId: string): Promise<ApiResponse<Guardian[]>> =>
    enterpriseFetch<Guardian[]>(`/api/v1/students/${studentId}/guardians`),

  addGuardian: (studentId: string, guardianId: string, relationship: string): Promise<ApiResponse<Guardian>> =>
    enterpriseFetch<Guardian>(`/api/v1/students/${studentId}/guardians`, {
      method: 'POST',
      body: JSON.stringify({ guardian_id: guardianId, relationship }),
    }),

  removeGuardian: (studentId: string, guardianId: string): Promise<ApiResponse<null>> =>
    enterpriseFetch<null>(`/api/v1/students/${studentId}/guardians/${guardianId}`, { method: 'DELETE' }),

  setPrimaryGuardian: (studentId: string, guardianId: string): Promise<ApiResponse<Guardian>> =>
    enterpriseFetch<Guardian>(`/api/v1/students/${studentId}/guardians/${guardianId}/primary`, { method: 'PATCH' }),

  /** Emergency contacts */
  addEmergencyContact: (
    studentId: string,
    contact: { name: string; relationship: string; phone: string }
  ): Promise<ApiResponse<EmergencyContact>> =>
    enterpriseFetch<EmergencyContact>(`/api/v1/students/${studentId}/emergency-contacts`, {
      method: 'POST',
      body: JSON.stringify(contact),
    }),
}
