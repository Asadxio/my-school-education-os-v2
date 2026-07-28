/**
 * Library API Service
 * Endpoint base: /api/v1/library/*
 */
import { enterpriseFetch } from '../api-client'
import type { ApiResponse } from './types'

// ─── Domain Types ─────────────────────────────────────────────

export interface Book {
  id: string
  tenant_id: string
  campus_id: string
  isbn: string | null
  title: string
  author: string
  publisher: string | null
  edition: string | null
  category: string
  subject: string | null
  language: string
  rack_location: string | null
}

export interface BookCopy {
  id: string
  book_id: string
  accession_number: string
  barcode: string
  rfid_tag: string | null
  status: 'AVAILABLE' | 'LOANED' | 'RESERVED' | 'LOST' | 'DAMAGED'
  condition: 'NEW' | 'GOOD' | 'FAIR' | 'POOR'
}

export interface LibraryLoan {
  id: string
  copy_id: string
  borrower_id: string
  borrower_role: string
  issued_at: string
  due_date: string
  returned_at: string | null
  status: 'ACTIVE' | 'RETURNED' | 'OVERDUE' | 'LOST'
}

export interface LibraryFine {
  id: string
  loan_id: string
  borrower_id: string
  amount: number
  paid_amount: number
  status: 'UNPAID' | 'PARTIALLY_PAID' | 'PAID' | 'WAIVED'
}

export interface LibraryReservation {
  id: string
  book_id: string
  borrower_id: string
  borrower_role: string
  reserved_at: string
  status: 'PENDING' | 'FULFILLED' | 'CANCELLED' | 'EXPIRED'
}

// ─── Input Types ──────────────────────────────────────────────

export interface CreateBookInput {
  campus_id: string
  title: string
  author: string
  category: string
  isbn?: string
  publisher?: string
  edition?: string
  publication_year?: number
  subject?: string
  language?: string
  rack_location?: string
  purchase_order?: string
  vendor?: string
  invoice_reference?: string
  donation_flag?: boolean
}

export interface CreateBookCopyInput {
  accession_number: string
  barcode: string
  rfid_tag?: string
  condition?: 'NEW' | 'GOOD' | 'FAIR' | 'POOR'
  acquisition_date?: string
  acquisition_cost?: number
  supplier_id?: string
  funding_source?: string
  replacement_cost?: number
}

export interface IssueBookInput {
  campus_id: string
  copy_id: string
  borrower_id: string
  borrower_role: string
}

export interface ReturnBookInput {
  returned_by: string
  condition_after_return?: 'NEW' | 'GOOD' | 'FAIR' | 'POOR'
  damage_notes?: string
}

export interface ReserveBookInput {
  borrower_id: string
  borrower_role: string
}

// ─── API Functions ────────────────────────────────────────────

export const libraryApi = {
  // Books Catalog
  getBooks: (campusId: string = 'default_campus'): Promise<ApiResponse<Book[]>> =>
    enterpriseFetch<Book[]>(`/api/v1/library/books?campus_id=${campusId}`),

  createBook: (input: CreateBookInput): Promise<ApiResponse<Book>> =>
    enterpriseFetch<Book>('/api/v1/library/books', {
      method: 'POST',
      body: JSON.stringify(input),
    }),

  getBookById: (id: string): Promise<ApiResponse<Book>> =>
    enterpriseFetch<Book>(`/api/v1/library/books/${id}`),

  // Copies
  addCopy: (bookId: string, input: CreateBookCopyInput): Promise<ApiResponse<BookCopy>> =>
    enterpriseFetch<BookCopy>(`/api/v1/library/books/${bookId}/copies`, {
      method: 'POST',
      body: JSON.stringify(input),
    }),

  getCopyByBarcode: (barcode: string): Promise<ApiResponse<BookCopy>> =>
    enterpriseFetch<BookCopy>(`/api/v1/library/copies/barcode/${barcode}`),

  // Circulation
  issueBook: (input: IssueBookInput): Promise<ApiResponse<LibraryLoan>> =>
    enterpriseFetch<LibraryLoan>('/api/v1/library/loans/issue', {
      method: 'POST',
      body: JSON.stringify(input),
    }),

  returnBook: (loanId: string, input: ReturnBookInput): Promise<ApiResponse<LibraryLoan>> =>
    enterpriseFetch<LibraryLoan>(`/api/v1/library/loans/${loanId}/return`, {
      method: 'POST',
      body: JSON.stringify(input),
    }),

  renewLoan: (loanId: string, borrowerId: string): Promise<ApiResponse<LibraryLoan>> =>
    enterpriseFetch<LibraryLoan>(`/api/v1/library/loans/${loanId}/renew?borrower_id=${borrowerId}`, {
      method: 'POST',
    }),

  // Reservations
  reserveBook: (bookId: string, input: ReserveBookInput): Promise<ApiResponse<LibraryReservation>> =>
    enterpriseFetch<LibraryReservation>(`/api/v1/library/books/${bookId}/reserve`, {
      method: 'POST',
      body: JSON.stringify(input),
    }),

  // Fines
  payFine: (fineId: string, input: { amount: number; performed_by: string; remarks?: string }): Promise<ApiResponse<LibraryFine>> =>
    enterpriseFetch<LibraryFine>(`/api/v1/library/fines/${fineId}/pay`, {
      method: 'POST',
      body: JSON.stringify(input),
    }),

  // Analytics
  getAnalytics: (campusId: string = 'default_campus'): Promise<ApiResponse<any>> =>
    enterpriseFetch<any>(`/api/v1/library/analytics?campus_id=${campusId}`),
}
