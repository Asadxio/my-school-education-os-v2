/**
 * Examination API Service
 * Endpoint base: /api/v1/examination/*
 */
import { enterpriseFetch } from '../api-client'
import type { ApiResponse } from './types'

// ─── Domain Types ─────────────────────────────────────────────

export interface ExamSession {
  id: string
  name: string
  term: string
  academic_year: string
  campus_id: string
  status: 'DRAFT' | 'SCHEDULED' | 'IN_PROGRESS' | 'COMPLETED' | 'APPROVED'
  start_date?: string
  end_date?: string
}

export interface SubjectExam {
  id: string
  session_id: string
  subject_id: string
  section_id: string
  exam_date?: string
  max_marks: number
  pass_marks: number
  subject_name?: string
  status?: string
}

export interface StudentMark {
  student_id: string
  student_name?: string
  marks_obtained: number
  grade?: string
  remarks?: string
}

export interface ExamResult {
  student_id: string
  student_name?: string
  total_marks: number
  percentage: number
  grade: string
  rank?: number
  subjects: Array<{
    subject_name: string
    marks_obtained: number
    max_marks: number
    grade: string
  }>
}

export interface ReportCard {
  student_id: string
  session_id: string
  academic_year: string
  term: string
  results: ExamResult
  generated_at?: string
  published?: boolean
}

// ─── API Functions ────────────────────────────────────────────

export const examinationApi = {
  /** List exam sessions for a campus */
  getSessions: (
    campusId: string = 'default_campus',
    academicYear?: string,
    term?: string
  ): Promise<ApiResponse<ExamSession[]>> => {
    const params = new URLSearchParams({ campus_id: campusId, tenant_id: 'default' })
    if (academicYear) params.set('academic_year', academicYear)
    if (term) params.set('term', term)
    return enterpriseFetch<ExamSession[]>(`/api/v1/examination/sessions?${params.toString()}`)
  },

  /** Get a single exam session */
  getSession: (sessionId: string): Promise<ApiResponse<ExamSession>> =>
    enterpriseFetch<ExamSession>(`/api/v1/examination/sessions/${sessionId}?tenant_id=default`),

  /** List subject exams for a session */
  getSubjectExams: (sessionId: string, sectionId?: string): Promise<ApiResponse<SubjectExam[]>> => {
    const params = new URLSearchParams({ tenant_id: 'default' })
    if (sectionId) params.set('section_id', sectionId)
    return enterpriseFetch<SubjectExam[]>(
      `/api/v1/examination/sessions/${sessionId}/subject-exams?${params.toString()}`
    )
  },

  /** Get marks for a subject exam */
  getMarks: (subjectExamId: string): Promise<ApiResponse<StudentMark[]>> =>
    enterpriseFetch<StudentMark[]>(
      `/api/v1/examination/subject-exams/${subjectExamId}/marks?tenant_id=default`
    ),

  /** Submit marks for a subject exam */
  submitMarks: (
    subjectExamId: string,
    marks: Array<{ student_id: string; marks_obtained: number; remarks?: string }>,
    submittedBy: string
  ): Promise<ApiResponse<unknown>> =>
    enterpriseFetch(`/api/v1/examination/subject-exams/${subjectExamId}/marks?tenant_id=default`, {
      method: 'POST',
      body: JSON.stringify({ marks, submitted_by: submittedBy }),
    }),

  /** Get exam session results */
  getResults: (sessionId: string, sectionId?: string): Promise<ApiResponse<ExamResult[]>> => {
    const params = new URLSearchParams({ tenant_id: 'default' })
    if (sectionId) params.set('section_id', sectionId)
    return enterpriseFetch<ExamResult[]>(
      `/api/v1/examination/sessions/${sessionId}/results?${params.toString()}`
    )
  },

  /** Get report cards for a student */
  getReportCards: (studentId: string): Promise<ApiResponse<ReportCard[]>> =>
    enterpriseFetch<ReportCard[]>(
      `/api/v1/examination/report-cards/${studentId}?tenant_id=default`
    ),

  /** Get transcript for a student */
  getTranscript: (studentId: string): Promise<ApiResponse<unknown>> =>
    enterpriseFetch(`/api/v1/examination/transcripts/${studentId}?tenant_id=default`),

  /** Get exam session analytics for a section */
  getAnalytics: (sessionId: string, sectionId: string): Promise<ApiResponse<unknown>> =>
    enterpriseFetch(
      `/api/v1/examination/sessions/${sessionId}/analytics?section_id=${sectionId}&tenant_id=default`
    ),

  /** Principal approve exam session */
  principalApprove: (sessionId: string): Promise<ApiResponse<unknown>> =>
    enterpriseFetch(`/api/v1/examination/sessions/${sessionId}/principal-approve?tenant_id=default`, {
      method: 'PATCH',
    }),
}
