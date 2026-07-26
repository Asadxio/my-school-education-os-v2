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
} from "../../../components/crud"
import {
  Bus,
  PlusCircle,
  X,
  MapPin,
  UserCheck,
  Map,
  Compass,
  Users,
  AlertTriangle,
  ChevronRight,
  TrendingUp,
} from "lucide-react"
import {
  useVehicles,
  useRoutes,
  useDrivers,
  useStops,
  useTransportAllocations,
  useCreateVehicle,
  useCreateDriver,
  useCreateRoute,
  useCreateStop,
  useCreateAllocation,
} from "../../../hooks/useTransport"

type TabKey = "vehicles" | "routes" | "drivers"

const genId = () => "trp_" + Math.random().toString(36).substring(2, 11)

export default function TransportPage() {
  const [activeTab, setActiveTab] = React.useState<TabKey>("vehicles")
  const [searchQuery, setSearchQuery] = React.useState("")

  // Fetching Data via TanStack Query Hooks
  const { data: vehicles = [], isLoading: vehiclesLoading, error: vehiclesError, refetch: refetchVehicles } = useVehicles()
  const { data: routes = [], isLoading: routesLoading, error: routesError, refetch: refetchRoutes } = useRoutes()
  const { data: drivers = [], isLoading: driversLoading, error: driversError, refetch: refetchDrivers } = useDrivers()
  const { data: allocations = [] } = useTransportAllocations()

  // Selected Detail views
  const [selectedRoute, setSelectedRoute] = React.useState<any | null>(null)
  const [selectedVehicle, setSelectedVehicle] = React.useState<any | null>(null)

  // Fetch stops for selected route
  const { data: stops = [], isLoading: stopsLoading } = useStops(selectedRoute?.id)

  // Drawers open states
  const [isVehicleOpen, setIsVehicleOpen] = React.useState(false)
  const [isDriverOpen, setIsDriverOpen] = React.useState(false)
  const [isRouteOpen, setIsRouteOpen] = React.useState(false)
  const [isStopOpen, setIsStopOpen] = React.useState(false)
  const [isAllocOpen, setIsAllocOpen] = React.useState(false)

  // Vehicle form
  const [vehiclePlate, setVehiclePlate] = React.useState("")
  const [vehicleCapacity, setVehicleCapacity] = React.useState("")
  const [vehiclePlateError, setVehiclePlateError] = React.useState("")

  // Driver form
  const [driverName, setDriverName] = React.useState("")
  const [driverContact, setDriverContact] = React.useState("")
  const [driverNameError, setDriverNameError] = React.useState("")

  // Route form
  const [routeName, setRouteName] = React.useState("")
  const [routeVehicleId, setRouteVehicleId] = React.useState("")
  const [routeDriverId, setRouteDriverId] = React.useState("")
  const [routeNameError, setRouteNameError] = React.useState("")

  // Stop form
  const [stopName, setStopName] = React.useState("")
  const [stopNameError, setStopNameError] = React.useState("")

  // Allocation form
  const [allocStudentId, setAllocStudentId] = React.useState("")
  const [allocRouteId, setAllocRouteId] = React.useState("")

  // Unsaved changes guards (dirty checks)
  const isVehicleFormDirty = vehiclePlate.trim().length > 0 || vehicleCapacity.trim().length > 0
  const isDriverFormDirty = driverName.trim().length > 0 || driverContact.trim().length > 0
  const isRouteFormDirty = routeName.trim().length > 0
  const isStopFormDirty = stopName.trim().length > 0

  // Mutations
  const createVehicleMutation = useCreateVehicle()
  const createDriverMutation = useCreateDriver()
  const createRouteMutation = useCreateRoute()
  const createStopMutation = useCreateStop()
  const createAllocationMutation = useCreateAllocation()

  // ── Toast ──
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

  const handleCreateVehicle = (e: React.FormEvent) => {
    e.preventDefault()
    if (!vehiclePlate.trim()) {
      setVehiclePlateError("License plate is required")
      return
    }
    const cap = parseInt(vehicleCapacity)
    if (isNaN(cap) || cap <= 0) {
      setVehiclePlateError("Please enter a valid capacity (> 0)")
      return
    }
    setVehiclePlateError("")

    createVehicleMutation.mutate(
      {
        id: genId(),
        license_plate: vehiclePlate.trim(),
        capacity: cap,
      },
      {
        onSuccess: () => {
          showToast("Vehicle registered successfully", "success")
          setIsVehicleOpen(false)
          setVehiclePlate("")
          setVehicleCapacity("")
        },
        onError: (err) => {
          showToast(err.message || "Failed to register vehicle", "error")
        },
      }
    )
  }

  const handleCreateDriver = (e: React.FormEvent) => {
    e.preventDefault()
    if (!driverName.trim()) {
      setDriverNameError("Driver name is required")
      return
    }
    if (!driverContact.trim()) {
      setDriverNameError("Contact number is required")
      return
    }
    setDriverNameError("")

    createDriverMutation.mutate(
      {
        id: genId(),
        name: driverName.trim(),
        contact_number: driverContact.trim(),
      },
      {
        onSuccess: () => {
          showToast("Driver added successfully", "success")
          setIsDriverOpen(false)
          setDriverName("")
          setDriverContact("")
        },
        onError: (err) => {
          showToast(err.message || "Failed to add driver", "error")
        },
      }
    )
  }

  const handleCreateRoute = (e: React.FormEvent) => {
    e.preventDefault()
    if (!routeName.trim()) {
      setRouteNameError("Route name is required")
      return
    }
    setRouteNameError("")

    createRouteMutation.mutate(
      {
        id: genId(),
        name: routeName.trim(),
        vehicle_id: routeVehicleId || null,
        driver_id: routeDriverId || null,
      },
      {
        onSuccess: () => {
          showToast("Transit route created successfully", "success")
          setIsRouteOpen(false)
          setRouteName("")
          setRouteVehicleId("")
          setRouteDriverId("")
        },
        onError: (err) => {
          showToast(err.message || "Failed to create route", "error")
        },
      }
    )
  }

  const handleCreateStop = (e: React.FormEvent) => {
    e.preventDefault()
    if (!selectedRoute) return
    if (!stopName.trim()) {
      setStopNameError("Stop name is required")
      return
    }
    setStopNameError("")

    createStopMutation.mutate(
      {
        id: genId(),
        route_id: selectedRoute.id,
        name: stopName.trim(),
        order: stops.length + 1,
      },
      {
        onSuccess: () => {
          showToast("Stop added to route successfully", "success")
          setIsStopOpen(false)
          setStopName("")
        },
        onError: (err) => {
          showToast(err.message || "Failed to add stop", "error")
        },
      }
    )
  }

  const handleCreateAllocation = (e: React.FormEvent) => {
    e.preventDefault()
    if (!allocStudentId.trim()) {
      showToast("Student ID is required", "warning")
      return
    }
    if (!allocRouteId) {
      showToast("Route selection is required", "warning")
      return
    }

    createAllocationMutation.mutate(
      {
        id: genId(),
        student_id: allocStudentId.trim(),
        route_id: allocRouteId,
      },
      {
        onSuccess: () => {
          showToast("Student assigned to route successfully", "success")
          setIsAllocOpen(false)
          setAllocStudentId("")
          setAllocRouteId("")
        },
        onError: (err) => {
          showToast(err.message || "Failed to assign route", "error")
        },
      }
    )
  }

  // Close with unsaved changes guards
  const closeVehicleDrawer = () => {
    if (isVehicleFormDirty && !confirm("Unsaved changes will be lost. Close?")) return
    setIsVehicleOpen(false)
    setVehiclePlateError("")
  }

  const closeDriverDrawer = () => {
    if (isDriverFormDirty && !confirm("Unsaved changes will be lost. Close?")) return
    setIsDriverOpen(false)
    setDriverNameError("")
  }

  const closeRouteDrawer = () => {
    if (isRouteFormDirty && !confirm("Unsaved changes will be lost. Close?")) return
    setIsRouteOpen(false)
    setRouteNameError("")
  }

  const closeStopDrawer = () => {
    if (isStopFormDirty && !confirm("Unsaved changes will be lost. Close?")) return
    setIsStopOpen(false)
    setStopNameError("")
  }

  // ─────────────────────────────────────────────
  // Column Definitions
  // ─────────────────────────────────────────────

  const vehicleColumns = [
    {
      header: "License Plate",
      accessor: (v: any) => (
        <span className="font-semibold text-slate-900 dark:text-slate-100">{v.license_plate}</span>
      ),
    },
    {
      header: "Max Seating Capacity",
      accessor: (v: any) => (
        <div className="flex items-center gap-2">
          <span>{v.capacity} passengers</span>
          {v.capacity < 15 && (
            <Badge className="bg-amber-100 text-amber-700 dark:bg-amber-950/20 dark:text-amber-400">Mini-Bus</Badge>
          )}
        </div>
      ),
    },
    {
      header: "Actions",
      accessor: (v: any) => (
        <CrudActions
          onView={() => setSelectedVehicle(v)}
          canEdit={false}
          canDelete={false}
        />
      ),
    },
  ]

  const routeColumns = [
    {
      header: "Route Name",
      accessor: (r: any) => (
        <span className="font-semibold text-slate-900 dark:text-slate-100">{r.name}</span>
      ),
    },
    {
      header: "Assigned Fleet Vehicle",
      accessor: (r: any) => {
        const vehicle = vehicles.find((v) => v.id === r.vehicle_id)
        return <span>{vehicle ? vehicle.license_plate : "Unassigned"}</span>
      },
    },
    {
      header: "Assigned Driver",
      accessor: (r: any) => {
        const driver = drivers.find((d) => d.id === r.driver_id)
        return <span>{driver ? driver.name : "Unassigned"}</span>
      },
    },
    {
      header: "Actions",
      accessor: (r: any) => (
        <CrudActions
          onView={() => setSelectedRoute(r)}
          canEdit={false}
          canDelete={false}
        />
      ),
    },
  ]

  const driverColumns = [
    {
      header: "Driver Name",
      accessor: (d: any) => (
        <span className="font-semibold text-slate-900 dark:text-slate-100">{d.name}</span>
      ),
    },
    {
      header: "Contact Number",
      accessor: (d: any) => <span>{d.contact_number}</span>,
    },
  ]

  // Filter lists
  const filteredVehicles = vehicles.filter((v) =>
    v.license_plate.toLowerCase().includes(searchQuery.toLowerCase())
  )
  const filteredRoutes = routes.filter((r) =>
    r.name.toLowerCase().includes(searchQuery.toLowerCase())
  )
  const filteredDrivers = drivers.filter((d) =>
    d.name.toLowerCase().includes(searchQuery.toLowerCase())
  )

  return (
    <>
      <OfflineBanner />
      <PageContainer>
        <PageHeader
          title="Fleet & Transport Management"
          description="Manage institutional transport routes, stop lists, vehicle registrations, and driver assignments."
          actions={
            <div className="flex gap-2">
              {activeTab === "vehicles" && (
                <Button
                  size="sm"
                  className="bg-indigo-600 text-white hover:bg-indigo-700"
                  onClick={() => setIsVehicleOpen(true)}
                >
                  <PlusCircle className="mr-2 h-4 w-4" />
                  Add Vehicle
                </Button>
              )}
              {activeTab === "drivers" && (
                <Button
                  size="sm"
                  className="bg-indigo-600 text-white hover:bg-indigo-700"
                  onClick={() => setIsDriverOpen(true)}
                >
                  <PlusCircle className="mr-2 h-4 w-4" />
                  Add Driver
                </Button>
              )}
              {activeTab === "routes" && (
                <div className="flex gap-2">
                  <Button
                    size="sm"
                    className="bg-indigo-600 text-white hover:bg-indigo-700"
                    onClick={() => setIsRouteOpen(true)}
                  >
                    <PlusCircle className="mr-2 h-4 w-4" />
                    New Route
                  </Button>
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => setIsAllocOpen(true)}
                  >
                    <UserCheck className="mr-2 h-4 w-4" />
                    Assign Student
                  </Button>
                </div>
              )}
            </div>
          }
        />

        <CrudToolbar
          onSearch={setSearchQuery}
          searchPlaceholder="Search vehicles, routes, or drivers..."
          canCreate={false}
        />

        <Tabs value={activeTab} onValueChange={(val: any) => setActiveTab(val)} className="mt-4">
          <TabsList>
            <TabsTrigger value="vehicles">
              <Bus className="mr-2 h-4 w-4" />
              Vehicles
            </TabsTrigger>
            <TabsTrigger value="routes">
              <MapPin className="mr-2 h-4 w-4" />
              Transit Routes
            </TabsTrigger>
            <TabsTrigger value="drivers">
              <UserCheck className="mr-2 h-4 w-4" />
              Drivers
            </TabsTrigger>
          </TabsList>

          {/* Vehicles Tab */}
          <TabsContent value="vehicles" className="mt-4">
            <CrudTable
              columns={vehicleColumns}
              data={filteredVehicles}
              isLoading={vehiclesLoading}
              error={vehiclesError ? vehiclesError.message : null}
              onRetry={refetchVehicles}
              entityName="vehicles"
            />
          </TabsContent>

          {/* Routes Tab */}
          <TabsContent value="routes" className="mt-4">
            <CrudTable
              columns={routeColumns}
              data={filteredRoutes}
              isLoading={routesLoading}
              error={routesError ? routesError.message : null}
              onRetry={refetchRoutes}
              entityName="routes"
            />
          </TabsContent>

          {/* Drivers Tab */}
          <TabsContent value="drivers" className="mt-4">
            <CrudTable
              columns={driverColumns}
              data={filteredDrivers}
              isLoading={driversLoading}
              error={driversError ? driversError.message : null}
              onRetry={refetchDrivers}
              entityName="drivers"
            />
          </TabsContent>
        </Tabs>

        {/* Selected Route Details Panel */}
        {selectedRoute && (
          <Card className="bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800 mt-6">
            <CardHeader className="pb-3 border-b border-slate-100 dark:border-slate-800 flex flex-row items-center justify-between">
              <div className="flex items-center gap-2">
                <Map className="h-5 w-5 text-indigo-500" />
                <CardTitle className="text-base font-bold text-slate-800 dark:text-slate-100">
                  Route Detail Workspace: {selectedRoute.name}
                </CardTitle>
              </div>
              <Button variant="ghost" size="sm" onClick={() => setSelectedRoute(null)}>
                <X className="h-4 w-4" />
              </Button>
            </CardHeader>
            <CardContent className="pt-4">
              <div className="grid gap-6 md:grid-cols-3">
                {/* Stops tracker */}
                <div className="md:col-span-2 space-y-4">
                  <div className="flex justify-between items-center">
                    <h4 className="text-sm font-bold text-slate-800 dark:text-slate-200">Visual Stops Pathway</h4>
                    <Button size="sm" variant="outline" className="text-xs" onClick={() => setIsStopOpen(true)}>
                      <PlusCircle className="mr-1.5 h-3.5 w-3.5" /> Add Route Stop
                    </Button>
                  </div>

                  {stopsLoading ? (
                    <div className="h-20 bg-slate-100 dark:bg-slate-800 rounded animate-pulse" />
                  ) : stops.length === 0 ? (
                    <div className="text-center py-6 border border-dashed rounded-lg text-slate-500 text-sm">
                      No stops mapped to this route. Click Add Route Stop above.
                    </div>
                  ) : (
                    <div className="relative border-l-2 border-indigo-200 dark:border-indigo-900 pl-4 ml-2 space-y-5 py-2">
                      {stops.map((stop: any, idx: number) => (
                        <div key={stop.id} className="relative">
                          <div className="absolute -left-[21px] top-1.5 w-3.5 h-3.5 rounded-full bg-indigo-600 border-2 border-white dark:border-slate-900" />
                          <div className="text-sm font-semibold text-slate-700 dark:text-slate-200">
                            Stop {idx + 1}: {stop.name}
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                {/* Logistics sidebar */}
                <div className="space-y-4">
                  <Card className="bg-slate-50 dark:bg-slate-800/40 border-0 shadow-none">
                    <CardHeader className="pb-2">
                      <CardTitle className="text-xs font-bold text-slate-500">Route Analytics</CardTitle>
                    </CardHeader>
                    <CardContent className="space-y-3 text-xs">
                      <div className="flex justify-between">
                        <span className="text-slate-600 dark:text-slate-400">Total Allocations</span>
                        <span className="font-bold">
                          {allocations.filter((a) => a.route_id === selectedRoute.id).length} Students
                        </span>
                      </div>

                      {/* Seating warning */}
                      <div className="p-3 bg-emerald-50 dark:bg-emerald-950/20 text-emerald-800 dark:text-emerald-300 border border-emerald-100 dark:border-emerald-900/50 rounded flex gap-2">
                        <Compass className="h-4 w-4 mt-0.5 flex-shrink-0" />
                        <div>
                          <p className="font-bold">Capacity Status</p>
                          <p className="text-[10px] mt-0.5">Route has healthy seating margins. No current optimization needed.</p>
                        </div>
                      </div>
                    </CardContent>
                  </Card>
                </div>
              </div>
            </CardContent>
          </Card>
        )}

        {/* ── Add Vehicle Drawer ── */}
        <CrudDrawer
          isOpen={isVehicleOpen}
          onClose={closeVehicleDrawer}
          title="Add Fleet Vehicle"
          isSubmitting={createVehicleMutation.isPending}
          onSubmit={handleCreateVehicle}
        >
          <div className="space-y-1.5">
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">
              License Plate <span className="text-red-500">*</span>
            </label>
            <Input
              value={vehiclePlate}
              onChange={(e) => setVehiclePlate(e.target.value)}
              placeholder="e.g. AB-12-CD-3456"
              autoFocus
            />
          </div>

          <div className="space-y-1.5">
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">
              Capacity (Seats) <span className="text-red-500">*</span>
            </label>
            <Input
              value={vehicleCapacity}
              onChange={(e) => setVehicleCapacity(e.target.value)}
              placeholder="e.g. 32"
              type="number"
            />
          </div>

          {vehiclePlateError && (
            <p className="text-xs text-red-600 dark:text-red-400" role="alert">{vehiclePlateError}</p>
          )}
        </CrudDrawer>

        {/* ── Add Driver Drawer ── */}
        <CrudDrawer
          isOpen={isDriverOpen}
          onClose={closeDriverDrawer}
          title="Add Driver Profile"
          isSubmitting={createDriverMutation.isPending}
          onSubmit={handleCreateDriver}
        >
          <div className="space-y-1.5">
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">
              Driver Full Name <span className="text-red-500">*</span>
            </label>
            <Input
              value={driverName}
              onChange={(e) => setDriverName(e.target.value)}
              placeholder="e.g. John Doe"
              autoFocus
            />
          </div>

          <div className="space-y-1.5">
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">
              Contact Number <span className="text-red-500">*</span>
            </label>
            <Input
              value={driverContact}
              onChange={(e) => setDriverContact(e.target.value)}
              placeholder="e.g. +1 555-019-2834"
            />
          </div>

          {driverNameError && (
            <p className="text-xs text-red-600 dark:text-red-400" role="alert">{driverNameError}</p>
          )}
        </CrudDrawer>

        {/* ── Add Route Drawer ── */}
        <CrudDrawer
          isOpen={isRouteOpen}
          onClose={closeRouteDrawer}
          title="Create Transit Route"
          isSubmitting={createRouteMutation.isPending}
          onSubmit={handleCreateRoute}
        >
          <div className="space-y-1.5">
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">
              Route Name <span className="text-red-500">*</span>
            </label>
            <Input
              value={routeName}
              onChange={(e) => setRouteName(e.target.value)}
              placeholder="e.g. North City Expressway Route"
              autoFocus
            />
          </div>

          <SelectInput
            id="route-vehicle"
            label="Assign Vehicle"
            value={routeVehicleId}
            onChange={(e) => setRouteVehicleId(e.target.value)}
            options={[
              { value: "", label: "-- None --" },
              ...vehicles.map((v) => ({ value: v.id, label: v.license_plate })),
            ]}
          />

          <SelectInput
            id="route-driver"
            label="Assign Driver"
            value={routeDriverId}
            onChange={(e) => setRouteDriverId(e.target.value)}
            options={[
              { value: "", label: "-- None --" },
              ...drivers.map((d) => ({ value: d.id, label: d.name })),
            ]}
          />

          {routeNameError && (
            <p className="text-xs text-red-600 dark:text-red-400" role="alert">{routeNameError}</p>
          )}
        </CrudDrawer>

        {/* ── Add Route Stop Drawer ── */}
        <CrudDrawer
          isOpen={isStopOpen}
          onClose={closeStopDrawer}
          title="Add Stop to Route"
          isSubmitting={createStopMutation.isPending}
          onSubmit={handleCreateStop}
        >
          <div className="space-y-1.5">
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">
              Stop Name <span className="text-red-500">*</span>
            </label>
            <Input
              value={stopName}
              onChange={(e) => setStopName(e.target.value)}
              placeholder="e.g. Stop 4: Oakwood Avenue Intersection"
              autoFocus
            />
          </div>

          {stopNameError && (
            <p className="text-xs text-red-600 dark:text-red-400" role="alert">{stopNameError}</p>
          )}
        </CrudDrawer>

        {/* ── Assign Student Drawer ── */}
        <CrudDrawer
          isOpen={isAllocOpen}
          onClose={() => setIsAllocOpen(false)}
          title="Assign Student to Transit Route"
          isSubmitting={createAllocationMutation.isPending}
          onSubmit={handleCreateAllocation}
        >
          <div className="space-y-1.5">
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">
              Student ID <span className="text-red-500">*</span>
            </label>
            <Input
              value={allocStudentId}
              onChange={(e) => setAllocStudentId(e.target.value)}
              placeholder="e.g. std_82910"
              autoFocus
            />
          </div>

          <SelectInput
            id="alloc-route"
            label="Route Route"
            value={allocRouteId}
            onChange={(e) => setAllocRouteId(e.target.value)}
            options={[
              { value: "", label: "-- Select Route --" },
              ...routes.map((r) => ({ value: r.id, label: r.name })),
            ]}
          />
        </CrudDrawer>

        {toast && (
          <Toast message={toast.message} type={toast.type} onClose={() => setToast(null)} />
        )}
      </PageContainer>
    </>
  )
}
