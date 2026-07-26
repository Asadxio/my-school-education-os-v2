/**
 * useInventory — TanStack Query hooks for the Inventory module
 *
 * Wraps inventoryApi functions with standard React Query patterns:
 *  - useQuery     → reads (list/get)
 *  - useMutation  → writes (create, approve, reject, dispose, blacklist)
 */
import {
  useQuery,
  useMutation,
  useQueryClient,
  type UseQueryResult,
  type UseMutationResult,
} from '@tanstack/react-query'
import { inventoryApi } from '../lib/api/inventory'
import type {
  Vendor,
  Store,
  InventoryItem,
  PurchaseOrder,
  Asset,
  CreateVendorInput,
  CreateItemInput,
  CreatePOInput,
  CreateAssetInput,
} from '../lib/api/inventory'

// ─── Query Keys ────────────────────────────────────────────────────────────

export const inventoryKeys = {
  all: ['inventory'] as const,
  vendors: () => [...inventoryKeys.all, 'vendors'] as const,
  stores: () => [...inventoryKeys.all, 'stores'] as const,
  items: () => [...inventoryKeys.all, 'items'] as const,
  item: (id: string) => [...inventoryKeys.items(), id] as const,
  purchaseOrders: () => [...inventoryKeys.all, 'purchaseOrders'] as const,
  assets: () => [...inventoryKeys.all, 'assets'] as const,
  valuation: () => [...inventoryKeys.all, 'valuation'] as const,
}

// ─── Vendor Hooks ──────────────────────────────────────────────────────────

export function useVendors(): UseQueryResult<Vendor[], Error> {
  return useQuery({
    queryKey: inventoryKeys.vendors(),
    queryFn: async () => {
      const res = await inventoryApi.listVendors()
      return res.data ?? []
    },
    staleTime: 3 * 60 * 1000,
  })
}

export function useCreateVendor(): UseMutationResult<Vendor, Error, CreateVendorInput> {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: async (input: CreateVendorInput) => {
      const res = await inventoryApi.createVendor(input)
      if (!res.data) throw new Error(res.message || 'Failed to create vendor')
      return res.data
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: inventoryKeys.vendors() }),
  })
}

export function useBlacklistVendor(): UseMutationResult<
  Vendor,
  Error,
  { id: string; reason: string }
> {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: async ({ id, reason }) => {
      const res = await inventoryApi.blacklistVendor(id, reason)
      if (!res.data) throw new Error(res.message || 'Failed to blacklist vendor')
      return res.data
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: inventoryKeys.vendors() }),
  })
}

// ─── Store Hooks ───────────────────────────────────────────────────────────

export function useStores(): UseQueryResult<Store[], Error> {
  return useQuery({
    queryKey: inventoryKeys.stores(),
    queryFn: async () => {
      const res = await inventoryApi.listStores()
      return res.data ?? []
    },
    staleTime: 5 * 60 * 1000,
  })
}

export function useCreateStore(): UseMutationResult<
  Store,
  Error,
  { name: string; location?: string }
> {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: async (input) => {
      const res = await inventoryApi.createStore(input)
      if (!res.data) throw new Error(res.message || 'Failed to create store')
      return res.data
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: inventoryKeys.stores() }),
  })
}

// ─── Item / Catalog Hooks ──────────────────────────────────────────────────

export function useInventoryItems(): UseQueryResult<InventoryItem[], Error> {
  return useQuery({
    queryKey: inventoryKeys.items(),
    queryFn: async () => {
      const res = await inventoryApi.listItems()
      return res.data ?? []
    },
    staleTime: 2 * 60 * 1000,
  })
}

export function useCreateInventoryItem(): UseMutationResult<
  InventoryItem,
  Error,
  CreateItemInput
> {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: async (input: CreateItemInput) => {
      const res = await inventoryApi.createItem(input)
      if (!res.data) throw new Error(res.message || 'Failed to create item')
      return res.data
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: inventoryKeys.items() }),
  })
}

export function useDeleteInventoryItem(): UseMutationResult<void, Error, string> {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: async (id: string) => {
      await inventoryApi.deleteItem(id)
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: inventoryKeys.items() }),
  })
}

// ─── Purchase Order Hooks ──────────────────────────────────────────────────

export function usePurchaseOrders(): UseQueryResult<PurchaseOrder[], Error> {
  return useQuery({
    queryKey: inventoryKeys.purchaseOrders(),
    queryFn: async () => {
      const res = await inventoryApi.listPurchaseOrders()
      return res.data ?? []
    },
    staleTime: 2 * 60 * 1000,
  })
}

export function useCreatePurchaseOrder(): UseMutationResult<
  PurchaseOrder,
  Error,
  CreatePOInput
> {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: async (input: CreatePOInput) => {
      const res = await inventoryApi.createPurchaseOrder(input)
      if (!res.data) throw new Error(res.message || 'Failed to create PO')
      return res.data
    },
    onSuccess: () =>
      qc.invalidateQueries({ queryKey: inventoryKeys.purchaseOrders() }),
  })
}

export function useApprovePurchaseOrder(): UseMutationResult<PurchaseOrder, Error, string> {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: async (id: string) => {
      const res = await inventoryApi.approvePurchaseOrder(id)
      if (!res.data) throw new Error(res.message || 'Failed to approve PO')
      return res.data
    },
    onSuccess: () =>
      qc.invalidateQueries({ queryKey: inventoryKeys.purchaseOrders() }),
  })
}

export function useRejectPurchaseOrder(): UseMutationResult<
  PurchaseOrder,
  Error,
  { id: string; reason?: string }
> {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: async ({ id, reason }) => {
      const res = await inventoryApi.rejectPurchaseOrder(id, reason)
      if (!res.data) throw new Error(res.message || 'Failed to reject PO')
      return res.data
    },
    onSuccess: () =>
      qc.invalidateQueries({ queryKey: inventoryKeys.purchaseOrders() }),
  })
}

// ─── Asset Hooks ───────────────────────────────────────────────────────────

export function useAssets(): UseQueryResult<Asset[], Error> {
  return useQuery({
    queryKey: inventoryKeys.assets(),
    queryFn: async () => {
      const res = await inventoryApi.listAssets()
      return res.data ?? []
    },
    staleTime: 3 * 60 * 1000,
  })
}

export function useCreateAsset(): UseMutationResult<Asset, Error, CreateAssetInput> {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: async (input: CreateAssetInput) => {
      const res = await inventoryApi.createAsset(input)
      if (!res.data) throw new Error(res.message || 'Failed to register asset')
      return res.data
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: inventoryKeys.assets() }),
  })
}

export function useDisposeAsset(): UseMutationResult<
  Asset,
  Error,
  { id: string; reason?: string }
> {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: async ({ id, reason }) => {
      const res = await inventoryApi.disposeAsset(id, reason)
      if (!res.data) throw new Error(res.message || 'Failed to dispose asset')
      return res.data
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: inventoryKeys.assets() }),
  })
}
