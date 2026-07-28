/**
 * Admissions API Service
 * Endpoint base: /api/v1/admissions/*
 */
import { enterpriseFetch } from '../api-client'
import type { ApiResponse, PaginatedResponse, ListParams } from './types'

// ─── Domain Types ─────────────────────────────────────────────

export type ApplicantStatus =
  | 'DRAFT'
  | 'SUBMITTED'
  | 'UNDER_REVIEW'
  | 'APPROVED'
  | 'REJECTED'
  | 'WAITLISTED'

export interface Applicant {
  id: string
  first_name: string
  last_name: string
  email: string
  phone: string
  target_grade: string
  status: ApplicantStatus
  created_at: string
}

export interface ApplicantDocument {
  id: string
  document_type: string
  storage_key: string
  mime_type: string
  size: number
  status: string
}

export interface CreateApplicantInput {
  first_name: string
  last_name: string
  email: string
  phone: string
  target_grade: string
}

// ─── API Functions ────────────────────────────────────────────

export const admissionsApi = {
  /** Search/list applicants */
  search: (params: ListParams = {}): Promise<ApiResponse<PaginatedResponse<Applicant>>> => {
    const query = new URLSearchParams()
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== '') query.set(k, String(v))
    })
    const qs = query.toString() ? `?${query.toString()}` : ''
    return enterpriseFetch<PaginatedResponse<Applicant>>(`/api/v1/admissions/applicants${qs}`)
  },

  /** Get a single applicant */
  getById: (id: string): Promise<ApiResponse<Applicant>> =>
    enterpriseFetch<Applicant>(`/api/v1/admissions/applicants/${id}`),

  /** Create a new applicant */
  create: (input: CreateApplicantInput): Promise<ApiResponse<Applicant>> =>
    enterpriseFetch<Applicant>('/api/v1/admissions/applicants', {
      method: 'POST',
      body: JSON.stringify(input),
    }),

  /** Workflow transitions */
  submit: (id: string): Promise<ApiResponse<Applicant>> =>
    enterpriseFetch<Applicant>(`/api/v1/admissions/applicants/${id}/submit`, { method: 'POST' }),

  verify: (id: string): Promise<ApiResponse<Applicant>> =>
    enterpriseFetch<Applicant>(`/api/v1/admissions/applicants/${id}/verify`, { method: 'POST' }),

  approve: (id: string, admission_number?: string, notes?: string): Promise<ApiResponse<Applicant>> =>
    enterpriseFetch<Applicant>(`/api/v1/admissions/applicants/${id}/approve`, {
      method: 'POST',
      body: JSON.stringify({ admission_number, notes }),
    }),

  reject: (id: string, notes?: string): Promise<ApiResponse<Applicant>> =>
    enterpriseFetch<Applicant>(`/api/v1/admissions/applicants/${id}/reject`, {
      method: 'POST',
      body: JSON.stringify({ notes }),
    }),

  waitlist: (id: string): Promise<ApiResponse<Applicant>> =>
    enterpriseFetch<Applicant>(`/api/v1/admissions/applicants/${id}/waitlist`, { method: 'POST' }),
}
