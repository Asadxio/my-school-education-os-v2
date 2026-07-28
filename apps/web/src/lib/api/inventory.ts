/**
 * Inventory API Service
 * Endpoint base: /inventory/*
 *
 * Covers:
 *  - Vendors (list, get, create, blacklist)
 *  - Stores  (list, get, create)
 *  - Items / Catalog (list, get, create, update, stock ledger)
 *  - Purchase Orders (list, create, approve, reject)
 *  - Assets  (list, create, issue, return, dispose)
 *  - Valuations & Summaries
 */
import { enterpriseFetch } from '../api-client'
import type { ApiResponse } from './types'

// ─── Domain Types ──────────────────────────────────────────────────────────

export interface Vendor {
  id: string
  name: string
  email: string
  phone?: string
  category?: string
  status?: 'ACTIVE' | 'BLACKLISTED'
}

export interface Store {
  id: string
  name: string
  location?: string
}

export type ItemStatus = 'IN_STOCK' | 'LOW_STOCK' | 'OUT_OF_STOCK'

export interface InventoryItem {
  id: string
  name: string
  sku: string
  category: string
  quantity: number
  unit_cost: number
  store_id?: string
  status: ItemStatus
}

export type POStatus = 'PENDING' | 'APPROVED' | 'REJECTED' | 'SHIPPED' | 'DELIVERED'

export interface PurchaseOrder {
  id: string
  vendor_id: string
  vendor_name?: string
  item_name: string
  quantity: number
  unit_price: number
  total_cost: number
  status: POStatus
  created_at?: string
}

export interface Asset {
  id: string
  name: string
  category?: string
  serial_number?: string
  status?: 'AVAILABLE' | 'ISSUED' | 'DISPOSED'
  purchase_date?: string
  current_value?: number
}

// ─── Input Types ───────────────────────────────────────────────────────────

export interface CreateVendorInput {
  name: string
  email: string
  phone?: string
  category?: string
}

export interface CreateItemInput {
  name: string
  sku: string
  category: string
  quantity: number
  unit_cost: number
  store_id?: string
}

export interface CreatePOInput {
  vendor_id: string
  item_name: string
  quantity: number
  unit_price: number
}

export interface CreateAssetInput {
  name: string
  category?: string
  serial_number?: string
  purchase_date?: string
  purchase_cost?: number
}

// ─── API Functions ─────────────────────────────────────────────────────────

export const inventoryApi = {
  // ── Vendors ────────────────────────────────────────────────
  listVendors: (): Promise<ApiResponse<Vendor[]>> =>
    enterpriseFetch<Vendor[]>('/inventory/vendors'),

  getVendor: (id: string): Promise<ApiResponse<Vendor>> =>
    enterpriseFetch<Vendor>(`/inventory/vendors/${id}`),

  createVendor: (input: CreateVendorInput): Promise<ApiResponse<Vendor>> =>
    enterpriseFetch<Vendor>('/inventory/vendors', {
      method: 'POST',
      body: JSON.stringify(input),
    }),

  blacklistVendor: (id: string, reason: string): Promise<ApiResponse<Vendor>> =>
    enterpriseFetch<Vendor>(`/inventory/vendors/${id}/blacklist`, {
      method: 'POST',
      body: JSON.stringify({ reason }),
    }),

  // ── Stores ─────────────────────────────────────────────────
  listStores: (): Promise<ApiResponse<Store[]>> =>
    enterpriseFetch<Store[]>('/inventory/stores'),

  createStore: (input: { name: string; location?: string }): Promise<ApiResponse<Store>> =>
    enterpriseFetch<Store>('/inventory/stores', {
      method: 'POST',
      body: JSON.stringify(input),
    }),

  // ── Items / Catalog ────────────────────────────────────────
  listItems: (): Promise<ApiResponse<InventoryItem[]>> =>
    enterpriseFetch<InventoryItem[]>('/inventory/items'),

  getItem: (id: string): Promise<ApiResponse<InventoryItem>> =>
    enterpriseFetch<InventoryItem>(`/inventory/items/${id}`),

  createItem: (input: CreateItemInput): Promise<ApiResponse<InventoryItem>> =>
    enterpriseFetch<InventoryItem>('/inventory/items', {
      method: 'POST',
      body: JSON.stringify(input),
    }),

  deleteItem: (id: string): Promise<ApiResponse<null>> =>
    enterpriseFetch<null>(`/inventory/items/${id}`, { method: 'DELETE' }),

  getStockLedger: (itemId: string): Promise<ApiResponse<unknown[]>> =>
    enterpriseFetch<unknown[]>(`/inventory/items/${itemId}/ledger`),

  // ── Purchase Orders ────────────────────────────────────────
  listPurchaseOrders: (): Promise<ApiResponse<PurchaseOrder[]>> =>
    enterpriseFetch<PurchaseOrder[]>('/inventory/purchase-orders'),

  createPurchaseOrder: (input: CreatePOInput): Promise<ApiResponse<PurchaseOrder>> =>
    enterpriseFetch<PurchaseOrder>('/inventory/purchase-orders', {
      method: 'POST',
      body: JSON.stringify(input),
    }),

  approvePurchaseOrder: (id: string): Promise<ApiResponse<PurchaseOrder>> =>
    enterpriseFetch<PurchaseOrder>(`/inventory/purchase-orders/${id}/approve`, {
      method: 'POST',
    }),

  rejectPurchaseOrder: (id: string, reason?: string): Promise<ApiResponse<PurchaseOrder>> =>
    enterpriseFetch<PurchaseOrder>(`/inventory/purchase-orders/${id}/reject`, {
      method: 'POST',
      body: JSON.stringify({ reason }),
    }),

  // ── Assets ─────────────────────────────────────────────────
  listAssets: (): Promise<ApiResponse<Asset[]>> =>
    enterpriseFetch<Asset[]>('/inventory/assets'),

  createAsset: (input: CreateAssetInput): Promise<ApiResponse<Asset>> =>
    enterpriseFetch<Asset>('/inventory/assets', {
      method: 'POST',
      body: JSON.stringify(input),
    }),

  disposeAsset: (id: string, reason?: string): Promise<ApiResponse<Asset>> =>
    enterpriseFetch<Asset>(`/inventory/assets/${id}/dispose`, {
      method: 'POST',
      body: JSON.stringify({ reason }),
    }),

  // ── Valuation Summary ──────────────────────────────────────
  getValuationSummary: (): Promise<ApiResponse<unknown>> =>
    enterpriseFetch<unknown>('/inventory/valuation'),
}
