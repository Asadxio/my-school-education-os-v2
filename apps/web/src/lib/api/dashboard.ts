/**
 * Dashboard API Service
 * Aggregates KPI data from multiple backend endpoints.
 */
import { enterpriseFetch } from '../api-client'
import type { ApiResponse, PaginatedResponse } from './types'

// ─── Domain Types ─────────────────────────────────────────────

export interface DashboardKPIs {
  totalStudents: number
  totalApplicants: number
  activeFeePlans: number
  totalCourses: number
}

export interface KPIFetchResult {
  data: DashboardKPIs
  errors: string[]
}

// ─── Minimal response shapes we need from endpoints ───────────

interface StudentListItem { id: string }
interface ApplicantListItem { id: string }
interface FeePlanItem { id: string }
interface CourseItem { id: string }

// ─── API Functions ────────────────────────────────────────────

export const dashboardApi = {
  /**
   * Fetches KPI data from multiple endpoints in parallel.
   * Gracefully degrades — returns whatever is available and
   * reports individual endpoint errors.
   */
  getKPIs: async (): Promise<KPIFetchResult> => {
    const errors: string[] = []

    const [studentsRes, applicantsRes, feePlansRes, coursesRes] = await Promise.allSettled([
      enterpriseFetch<StudentListItem[]>('/api/v1/students?limit=1'),
      enterpriseFetch<PaginatedResponse<ApplicantListItem>>('/api/v1/admissions/applicants?limit=1'),
      enterpriseFetch<FeePlanItem[]>('/api/v1/finance/feeplans?limit=1'),
      enterpriseFetch<CourseItem[]>('/lms/courses'),
    ])

    // Extract student count — backend returns array, check length or total
    let totalStudents = 0
    if (studentsRes.status === 'fulfilled' && studentsRes.value.success) {
      const raw = studentsRes.value.data
      totalStudents = Array.isArray(raw) ? (raw as unknown[]).length : 0
    } else {
      errors.push('students')
    }

    // Extract applicant count — list endpoint with total in envelope
    let totalApplicants = 0
    if (applicantsRes.status === 'fulfilled' && applicantsRes.value.success) {
      const raw: unknown = applicantsRes.value.data
      // Could be paginated envelope or raw array
      if (raw && typeof raw === 'object' && 'total' in raw) {
        totalApplicants = (raw as PaginatedResponse<ApplicantListItem>).total
      } else if (Array.isArray(raw)) {
        totalApplicants = raw.length
      }
    } else {
      errors.push('applicants')
    }

    // Extract active fee plans count
    let activeFeePlans = 0
    if (feePlansRes.status === 'fulfilled' && feePlansRes.value.success) {
      const data = feePlansRes.value.data
      activeFeePlans = Array.isArray(data) ? data.length : 0
    } else {
      errors.push('feePlans')
    }

    // Extract LMS courses count
    let totalCourses = 0
    if (coursesRes.status === 'fulfilled' && coursesRes.value.success) {
      const data = coursesRes.value.data
      totalCourses = Array.isArray(data) ? data.length : 0
    } else {
      errors.push('courses')
    }

    return {
      data: { totalStudents, totalApplicants, activeFeePlans, totalCourses },
      errors,
    }
  },
  getRoleDashboard: async (): Promise<ApiResponse<any>> => {
    return enterpriseFetch<any>('/api/v1/crm/dashboard/role')
  },
  savePreferences: async (widgets: any[]): Promise<ApiResponse<any>> => {
    return enterpriseFetch<any>('/api/v1/crm/dashboard/preferences', {
      method: 'POST',
      body: JSON.stringify({ widgets }),
    })
  },
}
