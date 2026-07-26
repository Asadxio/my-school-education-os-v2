/**
 * TanStack Query hooks for the Transport module.
 */
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query"
import {
  transportApi,
  type CreateVehicleInput,
  type CreateDriverInput,
  type CreateRouteInput,
  type CreateStopInput,
} from "../lib/api"

// ─── Query Keys ───────────────────────────────────────────────
export const transportKeys = {
  all: ["transport"] as const,
  vehicles: () => [...transportKeys.all, "vehicles"] as const,
  drivers: () => [...transportKeys.all, "drivers"] as const,
  routes: () => [...transportKeys.all, "routes"] as const,
  stops: (routeId?: string) => [...transportKeys.all, "stops", routeId] as const,
  allocations: () => [...transportKeys.all, "allocations"] as const,
}

// ─── Query Hooks ──────────────────────────────────────────────

export function useVehicles() {
  return useQuery({
    queryKey: transportKeys.vehicles(),
    queryFn: async () => {
      const res = await transportApi.getVehicles()
      if (!res.success) throw new Error(res.message)
      return res.data ?? []
    },
  })
}

export function useDrivers() {
  return useQuery({
    queryKey: transportKeys.drivers(),
    queryFn: async () => {
      const res = await transportApi.getDrivers()
      if (!res.success) throw new Error(res.message)
      return res.data ?? []
    },
  })
}

export function useRoutes() {
  return useQuery({
    queryKey: transportKeys.routes(),
    queryFn: async () => {
      const res = await transportApi.getRoutes()
      if (!res.success) throw new Error(res.message)
      return res.data ?? []
    },
  })
}

export function useStops(routeId?: string) {
  return useQuery({
    queryKey: transportKeys.stops(routeId),
    queryFn: async () => {
      const res = await transportApi.getStops(routeId)
      if (!res.success) throw new Error(res.message)
      return res.data ?? []
    },
  })
}

export function useTransportAllocations() {
  return useQuery({
    queryKey: transportKeys.allocations(),
    queryFn: async () => {
      const res = await transportApi.getAllocations()
      if (!res.success) throw new Error(res.message)
      return res.data ?? []
    },
  })
}

// ─── Mutation Hooks ───────────────────────────────────────────

export function useCreateVehicle() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: CreateVehicleInput) => transportApi.createVehicle(input),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: transportKeys.vehicles() })
    },
  })
}

export function useCreateDriver() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: CreateDriverInput) => transportApi.createDriver(input),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: transportKeys.drivers() })
    },
  })
}

export function useCreateRoute() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: CreateRouteInput) => transportApi.createRoute(input),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: transportKeys.routes() })
    },
  })
}

export function useCreateStop() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: CreateStopInput) => transportApi.createStop(input),
    onSuccess: (_, variables) => {
      queryClient.invalidateQueries({ queryKey: transportKeys.stops(variables.route_id) })
    },
  })
}

export function useCreateAllocation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: { id: string; student_id: string; route_id: string; stop_id?: string | null }) =>
      transportApi.createAllocation(input),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: transportKeys.allocations() })
    },
  })
}

