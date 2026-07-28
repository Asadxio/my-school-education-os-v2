/**
 * Finance API Service
 * Endpoint base: /api/v1/finance/*
 */
import { enterpriseFetch } from '../api-client'
import type { ApiResponse, PaginatedResponse, ListParams } from './types'

// ─── Domain Types ─────────────────────────────────────────────

export interface FeeCategory {
  id: string
  name: string
  description: string
  created_at: string
}

export interface FeePlan {
  id: string
  name: string
  description: string
  total_amount: number
  academic_year_id: string
  created_at: string
}

export interface FeePlanItem {
  id: string
  fee_plan_id: string
  fee_category_id: string
  amount: number
  due_date: string | null
}

// ─── API Functions ────────────────────────────────────────────

export const financeApi = {
  // Fee Categories
  getCategories: (params: ListParams = {}): Promise<ApiResponse<PaginatedResponse<FeeCategory>>> => {
    const query = new URLSearchParams()
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== '') query.set(k, String(v))
    })
    const qs = query.toString() ? `?${query.toString()}` : ''
    return enterpriseFetch<PaginatedResponse<FeeCategory>>(`/api/v1/finance/feecategorys${qs}`)
  },

  createCategory: (input: { name: string; description: string }): Promise<ApiResponse<FeeCategory>> =>
    enterpriseFetch<FeeCategory>('/api/v1/finance/feecategorys', {
      method: 'POST',
      body: JSON.stringify(input),
    }),

  updateCategory: (id: string, input: Partial<{ name: string; description: string }>): Promise<ApiResponse<FeeCategory>> =>
    enterpriseFetch<FeeCategory>(`/api/v1/finance/feecategorys/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(input),
    }),

  deleteCategory: (id: string): Promise<ApiResponse<null>> =>
    enterpriseFetch<null>(`/api/v1/finance/feecategorys/${id}`, { method: 'DELETE' }),

  // Fee Plans
  getPlans: (): Promise<ApiResponse<FeePlan[]>> =>
    enterpriseFetch<FeePlan[]>('/api/v1/finance/feeplans'),

  createPlan: (input: { name: string; description: string; total_amount: number; academic_year_id: string }): Promise<ApiResponse<FeePlan>> =>
    enterpriseFetch<FeePlan>('/api/v1/finance/feeplans', {
      method: 'POST',
      body: JSON.stringify(input),
    }),

  assignPlan: (student_id: string, fee_plan_id: string): Promise<ApiResponse<unknown>> =>
    enterpriseFetch('/api/v1/finance/feeplans/assign', {
      method: 'POST',
      body: JSON.stringify({ student_id, fee_plan_id }),
    }),

  // Fee Plan Items
  getPlanItems: (feePlanId?: string): Promise<ApiResponse<FeePlanItem[]>> => {
    const url = feePlanId
      ? `/api/v1/finance/feeplanitems?fee_plan_id=${feePlanId}`
      : '/api/v1/finance/feeplanitems'
    return enterpriseFetch<FeePlanItem[]>(url)
  },
}
