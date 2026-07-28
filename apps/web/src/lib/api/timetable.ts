/**
 * Timetable API Service
 * Endpoint base: /api/v1/timetable/*
 */
import { enterpriseFetch } from '../api-client'
import type { ApiResponse } from './types'

// ─── Domain Types ─────────────────────────────────────────────

export interface BellSchedule {
  id: string
  campus_id: string
  name: string
  periods: Array<{
    period_number: number
    start_time: string
    end_time: string
    label?: string
  }>
}

export interface Classroom {
  id: string
  campus_id: string
  name: string
  capacity: number
  building?: string
  floor?: string
}

export interface TimetableSlot {
  id: string
  day_of_week: string
  time_slot_id: string
  subject_id: string
  teacher_id?: string
  classroom_id?: string
  section_id: string
  start_time?: string
  end_time?: string
  subject_name?: string
  teacher_name?: string
  classroom_name?: string
}

export interface DailyTimetable {
  date: string
  section_id: string
  slots: TimetableSlot[]
}

// ─── API Functions ────────────────────────────────────────────

export const timetableApi = {
  /** Get bell schedules for a campus */
  getBellSchedules: (campusId: string = 'default_campus'): Promise<ApiResponse<BellSchedule[]>> =>
    enterpriseFetch<BellSchedule[]>(`/api/v1/timetable/bell-schedules?campus_id=${campusId}`),

  /** Get classrooms for a campus */
  getClassrooms: (campusId: string = 'default_campus'): Promise<ApiResponse<Classroom[]>> =>
    enterpriseFetch<Classroom[]>(`/api/v1/timetable/classrooms?campus_id=${campusId}`),

  /** Get daily timetable for a section on a specific date */
  getDailyTimetable: (
    sectionId: string,
    targetDate: string, // YYYY-MM-DD
    campusId: string = 'default_campus'
  ): Promise<ApiResponse<DailyTimetable>> =>
    enterpriseFetch<DailyTimetable>(
      `/api/v1/timetable/daily?section_id=${sectionId}&target_date=${targetDate}&tenant_id=default`
    ),
}
