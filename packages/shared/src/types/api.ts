/**
 * Standard API Response envelope.
 * Every API endpoint must return this exact structure.
 */
export interface ApiResponse<T = unknown> {
  success: boolean;
  message: string;
  data: T | null;
  error_code: string | null;
  request_id: string;
  timestamp: string; // ISO 8601 UTC
}

export interface ApiErrorResponse extends ApiResponse<null> {
  success: false;
  error_code: string;
}

export interface PaginationMeta {
  page: number;
  per_page: number;
  total_items: number;
  total_pages: number;
}
