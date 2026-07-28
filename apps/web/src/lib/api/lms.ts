/**
 * LMS API Service
 * Endpoint base: /lms/*
 */
import { enterpriseFetch } from '../api-client'
import type { ApiResponse } from './types'

// ─── Domain Types ─────────────────────────────────────────────

export interface Course {
  id: string
  title: string
  description: string | null
}

export interface Lesson {
  id: string
  course_id: string
  title: string
  content: string | null
  order: number
}

export interface Assignment {
  id: string
  title: string
  description: string | null
}

export interface Quiz {
  id: string
  title: string
  description: string | null
}

export interface CreateCourseInput {
  id: string
  title: string
  description?: string | null
}

export interface CreateAssignmentInput {
  id: string
  title: string
  description?: string | null
}

// ─── API Functions ────────────────────────────────────────────

export const lmsApi = {
  /** List all courses */
  getCourses: (): Promise<ApiResponse<Course[]>> =>
    enterpriseFetch<Course[]>('/lms/courses'),

  /** Create a new course */
  createCourse: (input: CreateCourseInput): Promise<ApiResponse<Course>> =>
    enterpriseFetch<Course>('/lms/courses', {
      method: 'POST',
      body: JSON.stringify(input),
    }),

  /** List all lessons (optionally filtered by course_id) */
  getLessons: (courseId?: string): Promise<ApiResponse<Lesson[]>> => {
    const url = courseId ? `/lms/lessons?course_id=${courseId}` : '/lms/lessons'
    return enterpriseFetch<Lesson[]>(url)
  },

  /** Create a new lesson */
  createLesson: (input: { id: string; course_id: string; title: string; content?: string; order: number }): Promise<ApiResponse<Lesson>> =>
    enterpriseFetch<Lesson>('/lms/lessons', {
      method: 'POST',
      body: JSON.stringify(input),
    }),

  /** List all assignments */
  getAssignments: (): Promise<ApiResponse<Assignment[]>> =>
    enterpriseFetch<Assignment[]>('/lms/assignments'),

  /** Create a new assignment */
  createAssignment: (input: CreateAssignmentInput): Promise<ApiResponse<Assignment>> =>
    enterpriseFetch<Assignment>('/lms/assignments', {
      method: 'POST',
      body: JSON.stringify(input),
    }),

  /** List all quizzes */
  getQuizzes: (): Promise<ApiResponse<Quiz[]>> =>
    enterpriseFetch<Quiz[]>('/lms/quizzes'),
}
