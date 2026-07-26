"use client"

import * as React from "react"
import {
  PageContainer,
  PageHeader,
  Button,
  Badge,
  Input,
  SelectInput,
  Toast,
  OfflineBanner,
  Card,
  CardHeader,
  CardTitle,
  CardContent,
  Tabs,
  TabsList,
  TabsTrigger,
  TabsContent,
} from "../../../components/ui"
import {
  CrudTable,
  CrudDrawer,
  CrudToolbar,
  CrudActions,
  CrudDeleteDialog,
} from "../../../components/crud"
import {
  Package,
  PlusCircle,
  X,
  Truck,
  ShoppingCart,
  AlertTriangle,
  TrendingUp,
  Settings,
  Compass,
} from "lucide-react"

interface InventoryItem {
  id: string
  name: string
  sku: string
  category: string
  quantity: number
  unit_cost: number
  status: "IN_STOCK" | "LOW_STOCK" | "OUT_OF_STOCK"
}

interface Supplier {
  id: string
  name: string
  email: string
  phone: string
  category: string
}

interface PurchaseOrder {
  id: string
  supplierName: string
  itemOrdered: string
  qty: number
  totalCost: number
  status: "PENDING" | "APPROVED" | "SHIPPED"
}

const INITIAL_ITEMS: InventoryItem[] = [
  {
    id: "inv_1",
    name: "Lab Microscope X-400",
    sku: "SKU-MIC-400",
    category: "Lab Equipment",
    quantity: 12,
    unit_cost: 320,
    status: "IN_STOCK",
  },
  {
    id: "inv_2",
    name: "Ergonomic Office Chairs",
    sku: "SKU-CHR-ERG",
    category: "Furniture",
    quantity: 4,
    unit_cost: 150,
    status: "LOW_STOCK",
  },
  {
    id: "inv_3",
    name: "Whiteboard Dry Markers (Box of 12)",
    sku: "SKU-MKR-WHT",
    category: "Stationery",
    quantity: 0,
    unit_cost: 18,
    status: "OUT_OF_STOCK",
  },
]

const INITIAL_SUPPLIERS: Supplier[] = [
  {
    id: "sup_1",
    name: "Apex Scientific Supplies",
    email: "orders@apexscientific.com",
    phone: "+1 800-555-0199",
    category: "Lab Equipment",
  },
  {
    id: "sup_2",
    name: "Global School Furniture Ltd.",
    email: "sales@globalfurn.com",
    phone: "+1 800-555-0210",
    category: "Furniture",
  },
]

const INITIAL_ORDERS: PurchaseOrder[] = [
  {
    id: "po_1",
    supplierName: "Apex Scientific Supplies",
    itemOrdered: "Lab Microscope X-400",
    qty: 5,
    totalCost: 1600,
    status: "APPROVED",
  },
  {
    id: "po_2",
    supplierName: "Global School Furniture Ltd.",
    itemOrdered: "Ergonomic Office Chairs",
    qty: 20,
    totalCost: 3000,
    status: "PENDING",
  },
]

const CATEGORIES = ["Lab Equipment", "Furniture", "Stationery", "Sports", "IT Hardware"]

const genId = () => "inv_" + Math.random().toString(36).substring(2, 11)

export default function InventoryPage() {
  const [activeTab, setActiveTab] = React.useState("items")
  const [searchQuery, setSearchQuery] = React.useState("")

  // State storage (mock DB)
  const [items, setItems] = React.useState<InventoryItem[]>(INITIAL_ITEMS)
  const [suppliers, setSuppliers] = React.useState<Supplier[]>(INITIAL_SUPPLIERS)
  const [orders, setOrders] = React.useState<PurchaseOrder[]>(INITIAL_ORDERS)

  // Drawer / Selection states
  const [selectedItem, setSelectedItem] = React.useState<InventoryItem | null>(null)
  const [isItemOpen, setIsItemOpen] = React.useState(false)
  const [isSupplierOpen, setIsSupplierOpen] = React.useState(false)
  const [isOrderOpen, setIsOrderOpen] = React.useState(false)
  const [deleteTarget, setDeleteTarget] = React.useState<InventoryItem | null>(null)

  // Item form
  const [itemName, setItemName] = React.useState("")
  const [itemSku, setItemSku] = React.useState("")
  const [itemCategory, setItemCategory] = React.useState("Lab Equipment")
  const [itemQuantity, setItemQuantity] = React.useState("")
  const [itemCost, setItemCost] = React.useState("")
  const [formError, setFormError] = React.useState("")

  // Supplier form
  const [supName, setSupName] = React.useState("")
  const [supEmail, setSupEmail] = React.useState("")
  const [supPhone, setSupPhone] = React.useState("")
  const [supCategory, setSupCategory] = React.useState("Lab Equipment")

  // Order form
  const [orderSupplier, setOrderSupplier] = React.useState("")
  const [orderItem, setOrderItem] = React.useState("")
  const [orderQty, setOrderQty] = React.useState("")
  const [orderTotalCost, setOrderTotalCost] = React.useState("")

  // Unsaved changes guards (dirty checks)
  const isItemFormDirty = itemName.trim().length > 0 || itemSku.trim().length > 0 || itemQuantity.trim().length > 0
  const isSupplierFormDirty = supName.trim().length > 0 || supEmail.trim().length > 0

  // Toast
  const [toast, setToast] = React.useState<{
    message: string
    type: "success" | "error" | "info" | "warning"
  } | null>(null)

  const showToast = (
    message: string,
    type: "success" | "error" | "info" | "warning" = "info"
  ) => {
    setToast({ message, type })
    setTimeout(() => setToast(null), 4000)
  }

  // ─────────────────────────────────────────────
  // Submit Handlers
  // ─────────────────────────────────────────────

  const handleAddItem = (e: React.FormEvent) => {
    e.preventDefault()
    if (!itemName.trim() || !itemSku.trim() || !itemQuantity.trim() || !itemCost.trim()) {
      setFormError("All fields marked with * are required.")
      return
    }
    const qty = parseInt(itemQuantity)
    const cost = parseFloat(itemCost)
    if (isNaN(qty) || qty < 0 || isNaN(cost) || cost <= 0) {
      setFormError("Please enter valid positive values for quantity and unit cost.")
      return
    }
    setFormError("")

    let statusVal: "IN_STOCK" | "LOW_STOCK" | "OUT_OF_STOCK" = "IN_STOCK"
    if (qty === 0) statusVal = "OUT_OF_STOCK"
    else if (qty < 5) statusVal = "LOW_STOCK"

    const newItem: InventoryItem = {
      id: genId(),
      name: itemName.trim(),
      sku: itemSku.trim(),
      category: itemCategory,
      quantity: qty,
      unit_cost: cost,
      status: statusVal,
    }

    setItems((prev) => [newItem, ...prev])
    showToast("Inventory item added successfully", "success")
    setIsItemOpen(false)
    resetItemForm()
  }

  const handleAddSupplier = (e: React.FormEvent) => {
    e.preventDefault()
    if (!supName.trim() || !supEmail.trim()) {
      showToast("Supplier name and email are required", "warning")
      return
    }

    const newSup: Supplier = {
      id: genId(),
      name: supName.trim(),
      email: supEmail.trim(),
      phone: supPhone.trim(),
      category: supCategory,
    }

    setSuppliers((prev) => [newSup, ...prev])
    showToast("Supplier registered successfully", "success")
    setIsSupplierOpen(false)
    setSupName("")
    setSupEmail("")
    setSupPhone("")
  }

  const handleAddOrder = (e: React.FormEvent) => {
    e.preventDefault()
    if (!orderSupplier || !orderItem || !orderQty || !orderTotalCost) {
      showToast("All fields are required to place order", "warning")
      return
    }

    const newOrder: PurchaseOrder = {
      id: genId(),
      supplierName: orderSupplier,
      itemOrdered: orderItem,
      qty: parseInt(orderQty),
      totalCost: parseFloat(orderTotalCost),
      status: "PENDING",
    }

    setOrders((prev) => [newOrder, ...prev])
    showToast("Purchase order submitted successfully", "success")
    setIsOrderOpen(false)
    setOrderSupplier("")
    setOrderItem("")
    setOrderQty("")
    setOrderTotalCost("")
  }

  const handleDeleteItem = () => {
    if (!deleteTarget) return
    setItems((prev) => prev.filter((i) => i.id !== deleteTarget.id))
    showToast("Item deleted from catalog", "success")
    setDeleteTarget(null)
  }

  const resetItemForm = () => {
    setItemName("")
    setItemSku("")
    setItemCategory("Lab Equipment")
    setItemQuantity("")
    setItemCost("")
    setFormError("")
  }

  const closeItemDrawer = () => {
    if (isItemFormDirty && !confirm("Unsaved changes will be lost. Close?")) return
    setIsItemOpen(false)
    resetItemForm()
  }

  const closeSupplierDrawer = () => {
    if (isSupplierFormDirty && !confirm("Unsaved changes will be lost. Close?")) return
    setIsSupplierOpen(false)
    setSupName("")
    setSupEmail("")
    setSupPhone("")
  }

  // Columns for tables
  const itemColumns = [
    {
      header: "Item Name",
      accessor: (i: InventoryItem) => <span className="font-semibold text-slate-900 dark:text-slate-100">{i.name}</span>,
    },
    {
      header: "SKU Code",
      accessor: (i: InventoryItem) => <span className="font-mono text-xs">{i.sku}</span>,
    },
    {
      header: "Quantity",
      accessor: (i: InventoryItem) => <span>{i.quantity} units</span>,
    },
    {
      header: "Availability",
      accessor: (i: InventoryItem) => {
        const variants: Record<string, "success" | "warning" | "destructive"> = {
          IN_STOCK: "success",
          LOW_STOCK: "warning",
          OUT_OF_STOCK: "destructive",
        }
        return <Badge variant={variants[i.status]}>{i.status}</Badge>
      },
    },
    {
      header: "Actions",
      accessor: (i: InventoryItem) => (
        <CrudActions
          onView={() => setSelectedItem(i)}
          onDelete={() => setDeleteTarget(i)}
        />
      ),
    },
  ]

  const supplierColumns = [
    {
      header: "Supplier Name",
      accessor: (s: Supplier) => <span className="font-semibold">{s.name}</span>,
    },
    {
      header: "Contact Email",
      accessor: (s: Supplier) => <span>{s.email}</span>,
    },
    {
      header: "Supply Category",
      accessor: (s: Supplier) => <Badge>{s.category}</Badge>,
    },
  ]

  const filteredItems = items.filter((i) =>
    i.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
    i.sku.toLowerCase().includes(searchQuery.toLowerCase())
  )

  const filteredSuppliers = suppliers.filter((s) =>
    s.name.toLowerCase().includes(searchQuery.toLowerCase())
  )

  // Status Metrics
  const lowStockItems = items.filter((i) => i.status === "LOW_STOCK").length
  const outOfStockItems = items.filter((i) => i.status === "OUT_OF_STOCK").length

  return (
    <>
      <OfflineBanner />
      <PageContainer>
        <PageHeader
          title="Inventory & Resource Supplies"
          description="Manage institutional assets, keep track of consumables, register suppliers, and issue purchase orders."
          actions={
            <div className="flex gap-2">
              {activeTab === "items" && (
                <Button
                  size="sm"
                  className="bg-indigo-600 text-white hover:bg-indigo-700"
                  onClick={() => setIsItemOpen(true)}
                >
                  <PlusCircle className="mr-2 h-4 w-4" />
                  Add Stock Item
                </Button>
              )}
              {activeTab === "suppliers" && (
                <Button
                  size="sm"
                  className="bg-indigo-600 text-white hover:bg-indigo-700"
                  onClick={() => setIsSupplierOpen(true)}
                >
                  <PlusCircle className="mr-2 h-4 w-4" />
                  Add Supplier
                </Button>
              )}
              {activeTab === "orders" && (
                <Button
                  size="sm"
                  className="bg-indigo-600 text-white hover:bg-indigo-700"
                  onClick={() => setIsOrderOpen(true)}
                >
                  <ShoppingCart className="mr-2 h-4 w-4" />
                  Place Order
                </Button>
              )}
            </div>
          }
        />

        <Tabs value={activeTab} onValueChange={setActiveTab} className="space-y-6">
          <TabsList>
            <TabsTrigger value="items">Stock Catalog</TabsTrigger>
            <TabsTrigger value="suppliers">Supplier Directory</TabsTrigger>
            <TabsTrigger value="orders">Purchase Orders</TabsTrigger>
          </TabsList>

          {/* Stock Catalog Tab */}
          <TabsContent value="items" className="space-y-6">
            {/* KPI Badges */}
            {(lowStockItems > 0 || outOfStockItems > 0) && (
              <div className="p-3 bg-amber-50 dark:bg-amber-950/20 text-amber-800 dark:text-amber-300 border border-amber-100 dark:border-amber-900/50 rounded-lg flex items-center gap-2 text-xs">
                <AlertTriangle className="h-4 w-4 flex-shrink-0" />
                <div>
                  <strong>Stock Warning Alert:</strong> You have {lowStockItems} low stock items and {outOfStockItems} out of stock items in your catalog.
                </div>
              </div>
            )}

            <CrudToolbar
              onSearch={setSearchQuery}
              searchPlaceholder="Search catalog items, SKUs..."
              canCreate={false}
            />

            <CrudTable
              columns={itemColumns}
              data={filteredItems}
              isLoading={false}
              entityName="items"
            />

            {/* Selected Item detail panel */}
            {selectedItem && (
              <Card className="bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800">
                <CardHeader className="pb-3 border-b border-slate-100 dark:border-slate-800 flex flex-row items-center justify-between">
                  <div className="flex items-center gap-2">
                    <Package className="h-5 w-5 text-indigo-500" />
                    <CardTitle className="text-sm font-bold text-slate-800 dark:text-slate-100">
                      Catalog Item Workspace: {selectedItem.name}
                    </CardTitle>
                  </div>
                  <Button variant="ghost" size="sm" onClick={() => setSelectedItem(null)}>
                    <X className="h-4 w-4" />
                  </Button>
                </CardHeader>
                <CardContent className="pt-4 grid gap-6 md:grid-cols-2 text-xs">
                  <div className="space-y-2">
                    <p><strong className="text-slate-400">SKU Reference:</strong> {selectedItem.sku}</p>
                    <p><strong className="text-slate-400">Resource Category:</strong> {selectedItem.category}</p>
                    <p><strong className="text-slate-400">Units in Storage:</strong> {selectedItem.quantity} units</p>
                  </div>
                  <div className="space-y-2">
                    <p><strong className="text-slate-400">Estimated Unit Cost:</strong> ${selectedItem.unit_cost}</p>
                    <p><strong className="text-slate-400">Estimated Total Value:</strong> ${(selectedItem.unit_cost * selectedItem.quantity).toLocaleString()}</p>
                    <p><strong className="text-slate-400">Catalog status:</strong> <Badge>{selectedItem.status}</Badge></p>
                  </div>
                </CardContent>
              </Card>
            )}
          </TabsContent>

          {/* Suppliers Tab */}
          <TabsContent value="suppliers" className="space-y-6">
            <CrudToolbar
              onSearch={setSearchQuery}
              searchPlaceholder="Search supplier name..."
              canCreate={false}
            />
            <CrudTable
              columns={supplierColumns}
              data={filteredSuppliers}
              isLoading={false}
              entityName="suppliers"
            />
          </TabsContent>

          {/* Purchase Orders */}
          <TabsContent value="orders" className="space-y-6">
            <Card className="bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800">
              <CardHeader>
                <CardTitle className="text-sm font-bold text-slate-800 dark:text-slate-200">Requisitions & Purchasing Pipeline</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="border border-slate-200 dark:border-slate-800 rounded-lg overflow-hidden text-xs">
                  <table className="w-full text-left border-collapse">
                    <thead>
                      <tr className="bg-slate-50 dark:bg-slate-800/50 text-slate-500 font-semibold border-b border-slate-200 dark:border-slate-800">
                        <th className="p-3">Reference ID</th>
                        <th className="p-3">Supplier Name</th>
                        <th className="p-3">Item Ordered</th>
                        <th className="p-3">Order Qty</th>
                        <th className="p-3">Total Cost</th>
                        <th className="p-3">Status</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                      {orders.map((o) => (
                        <tr key={o.id}>
                          <td className="p-3 font-mono">{o.id}</td>
                          <td className="p-3 font-semibold">{o.supplierName}</td>
                          <td className="p-3">{o.itemOrdered}</td>
                          <td className="p-3">{o.qty} units</td>
                          <td className="p-3 font-bold">${o.totalCost.toLocaleString()}</td>
                          <td className="p-3">
                            <Badge variant={o.status === "APPROVED" ? "success" : "warning"}>
                              {o.status}
                            </Badge>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>

        {/* ── Add Stock Item Drawer ── */}
        <CrudDrawer
          isOpen={isItemOpen}
          onClose={closeItemDrawer}
          title="Add Stock Item"
          onSubmit={handleAddItem}
        >
          <div className="space-y-1.5">
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">Item Name *</label>
            <Input value={itemName} onChange={(e) => setItemName(e.target.value)} placeholder="e.g. Lab Microscope X-400" autoFocus />
          </div>

          <div className="space-y-1.5">
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">SKU Reference Code *</label>
            <Input value={itemSku} onChange={(e) => setItemSku(e.target.value)} placeholder="e.g. SKU-MIC-400" />
          </div>

          <SelectInput
            id="item-cat"
            label="Resource Category"
            value={itemCategory}
            onChange={(e) => setItemCategory(e.target.value)}
            options={CATEGORIES.map((cat) => ({ value: cat, label: cat }))}
          />

          <div className="space-y-1.5">
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">Starting Quantity *</label>
            <Input type="number" value={itemQuantity} onChange={(e) => setItemQuantity(e.target.value)} placeholder="e.g. 10" />
          </div>

          <div className="space-y-1.5">
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">Unit Cost ($) *</label>
            <Input type="number" value={itemCost} onChange={(e) => setItemCost(e.target.value)} placeholder="e.g. 320" />
          </div>

          {formError && <p className="text-xs text-red-600 dark:text-red-400" role="alert">{formError}</p>}
        </CrudDrawer>

        {/* ── Add Supplier Drawer ── */}
        <CrudDrawer
          isOpen={isSupplierOpen}
          onClose={closeSupplierDrawer}
          title="Register Supplier Partner"
          onSubmit={handleAddSupplier}
        >
          <div className="space-y-1.5">
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">Supplier Name *</label>
            <Input value={supName} onChange={(e) => setSupName(e.target.value)} placeholder="e.g. Apex Scientific Supplies" autoFocus />
          </div>

          <div className="space-y-1.5">
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">Contact Email *</label>
            <Input type="email" value={supEmail} onChange={(e) => setSupEmail(e.target.value)} placeholder="orders@apexscientific.com" />
          </div>

          <div className="space-y-1.5">
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">Contact Phone</label>
            <Input value={supPhone} onChange={(e) => setSupPhone(e.target.value)} placeholder="+1 800-555-0199" />
          </div>

          <SelectInput
            id="sup-cat"
            label="Preferred Supply Category"
            value={supCategory}
            onChange={(e) => setSupCategory(e.target.value)}
            options={CATEGORIES.map((cat) => ({ value: cat, label: cat }))}
          />
        </CrudDrawer>

        {/* ── Place Purchase Order Drawer ── */}
        <CrudDrawer
          isOpen={isOrderOpen}
          onClose={() => setIsOrderOpen(false)}
          title="Place Purchase Order"
          onSubmit={handleAddOrder}
        >
          <SelectInput
            id="ord-sup"
            label="Select Supplier"
            value={orderSupplier}
            onChange={(e) => setOrderSupplier(e.target.value)}
            options={[
              { value: "", label: "-- Select Supplier --" },
              ...suppliers.map((s) => ({ value: s.name, label: s.name })),
            ]}
          />

          <div className="space-y-1.5">
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">Item Name *</label>
            <Input value={orderItem} onChange={(e) => setOrderItem(e.target.value)} placeholder="e.g. Ergonomic Office Chairs" />
          </div>

          <div className="space-y-1.5">
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">Required Quantity *</label>
            <Input type="number" value={orderQty} onChange={(e) => setOrderQty(e.target.value)} placeholder="e.g. 20" />
          </div>

          <div className="space-y-1.5">
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">Total Budget Cost ($) *</label>
            <Input type="number" value={orderTotalCost} onChange={(e) => setOrderTotalCost(e.target.value)} placeholder="e.g. 3000" />
          </div>
        </CrudDrawer>

        {/* Delete Confirmation */}
        <CrudDeleteDialog
          isOpen={deleteTarget !== null}
          onClose={() => setDeleteTarget(null)}
          onConfirm={handleDeleteItem}
          entityName="stock item"
          entityLabel={deleteTarget ? deleteTarget.name : ""}
        />

        {toast && (
          <Toast message={toast.message} type={toast.type} onClose={() => setToast(null)} />
        )}
      </PageContainer>
    </>
  )
}
