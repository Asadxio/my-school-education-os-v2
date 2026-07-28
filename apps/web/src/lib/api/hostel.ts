/**
 * Hostel API Service
 * Endpoint base: /hostel/*
 */
import { enterpriseFetch } from '../api-client'
import type { ApiResponse } from './types'

// ─── Domain Types ─────────────────────────────────────────────

export interface Room {
  id: string
  room_number: string
  capacity: number
}

export interface Bed {
  id: string
  room_id: string
  bed_number: string
}

export interface Mess {
  id: string
  name: string
  capacity: number
}

export interface HostelAllocation {
  id: string
  student_id: string
  bed_id: string
  mess_id: string | null
}

// ─── Input Types ──────────────────────────────────────────────

export interface CreateRoomInput {
  id: string
  room_number: string
  capacity: number
}

export interface CreateBedInput {
  id: string
  room_id: string
  bed_number: string
}

export interface CreateHostelAllocationInput {
  id: string
  student_id: string
  bed_id: string
  mess_id?: string | null
}

// ─── API Functions ────────────────────────────────────────────

export const hostelApi = {
  // Rooms
  getRooms: (): Promise<ApiResponse<Room[]>> =>
    enterpriseFetch<Room[]>('/hostel/rooms'),

  createRoom: (input: CreateRoomInput): Promise<ApiResponse<Room>> =>
    enterpriseFetch<Room>('/hostel/rooms', {
      method: 'POST',
      body: JSON.stringify(input),
    }),

  // Beds (optionally filtered by room)
  getBeds: (roomId?: string): Promise<ApiResponse<Bed[]>> => {
    const url = roomId ? `/hostel/beds?room_id=${roomId}` : '/hostel/beds'
    return enterpriseFetch<Bed[]>(url)
  },

  createBed: (input: CreateBedInput): Promise<ApiResponse<Bed>> =>
    enterpriseFetch<Bed>('/hostel/beds', {
      method: 'POST',
      body: JSON.stringify(input),
    }),

  // Messes
  getMesses: (): Promise<ApiResponse<Mess[]>> =>
    enterpriseFetch<Mess[]>('/hostel/messes'),

  // Allocations
  getAllocations: (): Promise<ApiResponse<HostelAllocation[]>> =>
    enterpriseFetch<HostelAllocation[]>('/hostel/allocations'),

  createAllocation: (input: CreateHostelAllocationInput): Promise<ApiResponse<HostelAllocation>> =>
    enterpriseFetch<HostelAllocation>('/hostel/allocations', {
      method: 'POST',
      body: JSON.stringify(input),
    }),

  deleteAllocation: (id: string): Promise<ApiResponse<null>> =>
    enterpriseFetch<null>(`/hostel/allocations/${id}`, { method: 'DELETE' }),

  // Hostel attendance
  getAttendance: (): Promise<ApiResponse<unknown[]>> =>
    enterpriseFetch<unknown[]>('/hostel/attendance'),
}
