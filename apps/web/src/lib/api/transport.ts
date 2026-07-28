/**
 * Transport API Service
 * Endpoint base: /transport/*
 */
import { enterpriseFetch } from '../api-client'
import type { ApiResponse } from './types'

// ─── Domain Types ─────────────────────────────────────────────

export interface Vehicle {
  id: string
  license_plate: string
  capacity: number
}

export interface Driver {
  id: string
  name: string
  contact_number: string
}

export interface Route {
  id: string
  name: string
  vehicle_id: string | null
  driver_id: string | null
}

export interface Stop {
  id: string
  route_id: string
  name: string
  order: number
}

export interface Allocation {
  id: string
  student_id: string
  route_id: string
  stop_id?: string | null
}

// ─── Input Types ──────────────────────────────────────────────

export interface CreateVehicleInput {
  id: string
  license_plate: string
  capacity: number
}

export interface CreateDriverInput {
  id: string
  name: string
  contact_number: string
}

export interface CreateRouteInput {
  id: string
  name: string
  vehicle_id?: string | null
  driver_id?: string | null
}

export interface CreateStopInput {
  id: string
  route_id: string
  name: string
  order: number
}

// ─── API Functions ────────────────────────────────────────────

export const transportApi = {
  // Vehicles
  getVehicles: (): Promise<ApiResponse<Vehicle[]>> =>
    enterpriseFetch<Vehicle[]>('/transport/vehicles'),

  createVehicle: (input: CreateVehicleInput): Promise<ApiResponse<Vehicle>> =>
    enterpriseFetch<Vehicle>('/transport/vehicles', {
      method: 'POST',
      body: JSON.stringify(input),
    }),

  // Drivers
  getDrivers: (): Promise<ApiResponse<Driver[]>> =>
    enterpriseFetch<Driver[]>('/transport/drivers'),

  createDriver: (input: CreateDriverInput): Promise<ApiResponse<Driver>> =>
    enterpriseFetch<Driver>('/transport/drivers', {
      method: 'POST',
      body: JSON.stringify(input),
    }),

  // Routes
  getRoutes: (): Promise<ApiResponse<Route[]>> =>
    enterpriseFetch<Route[]>('/transport/routes'),

  createRoute: (input: CreateRouteInput): Promise<ApiResponse<Route>> =>
    enterpriseFetch<Route>('/transport/routes', {
      method: 'POST',
      body: JSON.stringify(input),
    }),

  // Stops (filtered by route)
  getStops: (routeId?: string): Promise<ApiResponse<Stop[]>> => {
    const url = routeId ? `/transport/stops?route_id=${routeId}` : '/transport/stops'
    return enterpriseFetch<Stop[]>(url)
  },

  createStop: (input: CreateStopInput): Promise<ApiResponse<Stop>> =>
    enterpriseFetch<Stop>('/transport/stops', {
      method: 'POST',
      body: JSON.stringify(input),
    }),

  // Allocations
  getAllocations: (): Promise<ApiResponse<Allocation[]>> =>
    enterpriseFetch<Allocation[]>('/transport/allocations'),

  createAllocation: (input: Omit<Allocation, 'id'> & { id: string }): Promise<ApiResponse<Allocation>> =>
    enterpriseFetch<Allocation>('/transport/allocations', {
      method: 'POST',
      body: JSON.stringify(input),
    }),
}
