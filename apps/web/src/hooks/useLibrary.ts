/**
 * TanStack Query hooks for the Library module.
 */
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query"
import { libraryApi } from "../lib/api"
import type { CreateBookInput, CreateBookCopyInput, IssueBookInput, ReturnBookInput } from "../lib/api"

export const libraryKeys = {
  all: ["library"] as const,
  books: (campusId?: string) => [...libraryKeys.all, "books", campusId] as const,
  analytics: (campusId?: string) => [...libraryKeys.all, "analytics", campusId] as const,
}

export function useLibraryBooks(campusId: string = "default_campus") {
  return useQuery({
    queryKey: libraryKeys.books(campusId),
    queryFn: async () => {
      const res = await libraryApi.getBooks(campusId)
      if (!res.success) throw new Error(res.message)
      return res.data ?? []
    },
  })
}

export function useLibraryAnalytics(campusId: string = "default_campus") {
  return useQuery({
    queryKey: libraryKeys.analytics(campusId),
    queryFn: async () => {
      const res = await libraryApi.getAnalytics(campusId)
      if (!res.success) throw new Error(res.message)
      return res.data ?? { total_books: 0, active_loans: 0, total_fines: 0 }
    },
  })
}

export function useCreateBook() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: CreateBookInput) => libraryApi.createBook(input),
    onSuccess: (_, variables) => {
      queryClient.invalidateQueries({ queryKey: libraryKeys.books(variables.campus_id) })
      queryClient.invalidateQueries({ queryKey: libraryKeys.analytics(variables.campus_id) })
    },
  })
}

export function useAddBookCopy() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (variables: { bookId: string; input: CreateBookCopyInput }) =>
      libraryApi.addCopy(variables.bookId, variables.input),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: libraryKeys.books() })
      queryClient.invalidateQueries({ queryKey: libraryKeys.analytics() })
    },
  })
}

export function useIssueBook() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: IssueBookInput) => libraryApi.issueBook(input),
    onSuccess: (_, variables) => {
      queryClient.invalidateQueries({ queryKey: libraryKeys.books(variables.campus_id) })
      queryClient.invalidateQueries({ queryKey: libraryKeys.analytics(variables.campus_id) })
    },
  })
}

export function useReturnBook() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (variables: { loanId: string; input: ReturnBookInput }) =>
      libraryApi.returnBook(variables.loanId, variables.input),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: libraryKeys.books() })
      queryClient.invalidateQueries({ queryKey: libraryKeys.analytics() })
    },
  })
}
