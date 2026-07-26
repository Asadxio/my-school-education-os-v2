/**
 * TanStack Query hooks for the LMS module.
 * Pages import these instead of calling lmsApi directly.
 */
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query"
import { lmsApi, type CreateCourseInput, type CreateAssignmentInput } from "../lib/api"

// ─── Query Keys ───────────────────────────────────────────────
export const lmsKeys = {
  all: ["lms"] as const,
  courses: () => [...lmsKeys.all, "courses"] as const,
  lessons: (courseId?: string) => [...lmsKeys.all, "lessons", courseId] as const,
  assignments: () => [...lmsKeys.all, "assignments"] as const,
  quizzes: () => [...lmsKeys.all, "quizzes"] as const,
}

// ─── Query Hooks ──────────────────────────────────────────────

export function useCourses() {
  return useQuery({
    queryKey: lmsKeys.courses(),
    queryFn: async () => {
      const res = await lmsApi.getCourses()
      if (!res.success) throw new Error(res.message)
      return res.data ?? []
    },
  })
}

export function useLessons(courseId?: string) {
  return useQuery({
    queryKey: lmsKeys.lessons(courseId),
    queryFn: async () => {
      const res = await lmsApi.getLessons(courseId)
      if (!res.success) throw new Error(res.message)
      return res.data ?? []
    },
    enabled: true, // always enabled so list page works
  })
}

export function useAssignments() {
  return useQuery({
    queryKey: lmsKeys.assignments(),
    queryFn: async () => {
      const res = await lmsApi.getAssignments()
      if (!res.success) throw new Error(res.message)
      return res.data ?? []
    },
  })
}

export function useQuizzes() {
  return useQuery({
    queryKey: lmsKeys.quizzes(),
    queryFn: async () => {
      const res = await lmsApi.getQuizzes()
      if (!res.success) throw new Error(res.message)
      return res.data ?? []
    },
  })
}

// ─── Mutation Hooks ───────────────────────────────────────────

export function useCreateCourse() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: CreateCourseInput) => lmsApi.createCourse(input),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: lmsKeys.courses() })
    },
  })
}

export function useCreateAssignment() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: CreateAssignmentInput) => lmsApi.createAssignment(input),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: lmsKeys.assignments() })
    },
  })
}

export function useCreateLesson() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: { id: string; course_id: string; title: string; content?: string; order: number }) =>
      lmsApi.createLesson(input),
    onSuccess: (_, variables) => {
      queryClient.invalidateQueries({ queryKey: lmsKeys.lessons(variables.course_id) })
      queryClient.invalidateQueries({ queryKey: lmsKeys.lessons() })
    },
  })
}

