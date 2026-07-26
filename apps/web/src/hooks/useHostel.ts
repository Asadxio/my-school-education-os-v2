/**
 * TanStack Query hooks for the Hostel module.
 */
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query"
import {
  hostelApi,
  type CreateRoomInput,
  type CreateBedInput,
  type CreateHostelAllocationInput,
} from "../lib/api"

// ─── Query Keys ───────────────────────────────────────────────
export const hostelKeys = {
  all: ["hostel"] as const,
  rooms: () => [...hostelKeys.all, "rooms"] as const,
  beds: (roomId?: string) => [...hostelKeys.all, "beds", roomId] as const,
  messes: () => [...hostelKeys.all, "messes"] as const,
  allocations: () => [...hostelKeys.all, "allocations"] as const,
}

// ─── Query Hooks ──────────────────────────────────────────────

export function useRooms() {
  return useQuery({
    queryKey: hostelKeys.rooms(),
    queryFn: async () => {
      const res = await hostelApi.getRooms()
      if (!res.success) throw new Error(res.message)
      return res.data ?? []
    },
  })
}

export function useBeds(roomId?: string) {
  return useQuery({
    queryKey: hostelKeys.beds(roomId),
    queryFn: async () => {
      const res = await hostelApi.getBeds(roomId)
      if (!res.success) throw new Error(res.message)
      return res.data ?? []
    },
  })
}

export function useMesses() {
  return useQuery({
    queryKey: hostelKeys.messes(),
    queryFn: async () => {
      const res = await hostelApi.getMesses()
      if (!res.success) throw new Error(res.message)
      return res.data ?? []
    },
  })
}

export function useHostelAllocations() {
  return useQuery({
    queryKey: hostelKeys.allocations(),
    queryFn: async () => {
      const res = await hostelApi.getAllocations()
      if (!res.success) throw new Error(res.message)
      return res.data ?? []
    },
  })
}

// ─── Mutation Hooks ───────────────────────────────────────────

export function useCreateRoom() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: CreateRoomInput) => hostelApi.createRoom(input),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: hostelKeys.rooms() })
    },
  })
}

export function useCreateBed() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: CreateBedInput) => hostelApi.createBed(input),
    onSuccess: (_, variables) => {
      queryClient.invalidateQueries({ queryKey: hostelKeys.beds(variables.room_id) })
      queryClient.invalidateQueries({ queryKey: hostelKeys.beds() })
    },
  })
}

export function useCreateHostelAllocation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: CreateHostelAllocationInput) => hostelApi.createAllocation(input),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: hostelKeys.allocations() })
    },
  })
}

export function useDeleteHostelAllocation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => hostelApi.deleteAllocation(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: hostelKeys.allocations() })
    },
  })
}
