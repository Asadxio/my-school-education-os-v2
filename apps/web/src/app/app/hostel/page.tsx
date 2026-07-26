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
  Building2,
  BedDouble,
  Users,
  PlusCircle,
  X,
  Trash2,
  Utensils,
  CreditCard,
  Compass,
  ArrowRight,
  TrendingUp,
} from "lucide-react"
import {
  useRooms,
  useBeds,
  useMesses,
  useHostelAllocations,
  useCreateRoom,
  useCreateBed,
  useCreateHostelAllocation,
  useDeleteHostelAllocation,
} from "../../../hooks/useHostel"

const genId = () => "hst_" + Math.random().toString(36).substring(2, 11)

export default function HostelPage() {
  const [activeTab, setActiveTab] = React.useState("occupancy")
  const [searchQuery, setSearchQuery] = React.useState("")

  // Fetching Data via TanStack Query Hooks
  const { data: rooms = [], isLoading: roomsLoading, error: roomsError, refetch: refetchRooms } = useRooms()
  const { data: messes = [], isLoading: messesLoading, refetch: refetchMesses } = useMesses()
  const { data: allocations = [], isLoading: allocationsLoading, error: allocationsError, refetch: refetchAllocations } = useHostelAllocations()

  // Selected Detail views
  const [selectedRoom, setSelectedRoom] = React.useState<any | null>(null)
  
  // Selected Room's beds query
  const { data: beds = [], isLoading: bedsLoading } = useBeds(selectedRoom?.id)

  // Drawers open states
  const [isRoomOpen, setIsRoomOpen] = React.useState(false)
  const [isBedOpen, setIsBedOpen] = React.useState(false)
  const [isAllocOpen, setIsAllocOpen] = React.useState(false)
  const [deleteTargetId, setDeleteTargetId] = React.useState<string | null>(null)

  // Room form
  const [roomNumber, setRoomNumber] = React.useState("")
  const [roomCapacity, setRoomCapacity] = React.useState("")
  const [roomNumberError, setRoomNumberError] = React.useState("")

  // Bed form
  const [bedNumber, setBedNumber] = React.useState("")
  const [bedNumberError, setBedNumberError] = React.useState("")

  // Allocation form
  const [allocStudentId, setAllocStudentId] = React.useState("")
  const [allocBedId, setAllocBedId] = React.useState("")
  const [allocMessId, setAllocMessId] = React.useState("")

  // Unsaved changes guards (dirty checks)
  const isRoomFormDirty = roomNumber.trim().length > 0 || roomCapacity.trim().length > 0
  const isBedFormDirty = bedNumber.trim().length > 0

  // Mutations
  const createRoomMutation = useCreateRoom()
  const createBedMutation = useCreateBed()
  const createAllocationMutation = useCreateHostelAllocation()
  const deleteAllocationMutation = useDeleteHostelAllocation()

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

  const handleCreateRoom = (e: React.FormEvent) => {
    e.preventDefault()
    if (!roomNumber.trim()) {
      setRoomNumberError("Room number is required")
      return
    }
    const cap = parseInt(roomCapacity)
    if (isNaN(cap) || cap <= 0) {
      setRoomNumberError("Please enter a valid capacity (> 0)")
      return
    }
    setRoomNumberError("")

    createRoomMutation.mutate(
      {
        id: genId(),
        room_number: roomNumber.trim(),
        capacity: cap,
      },
      {
        onSuccess: () => {
          showToast("Room added successfully", "success")
          setIsRoomOpen(false)
          setRoomNumber("")
          setRoomCapacity("")
        },
        onError: (err) => {
          showToast(err.message || "Failed to create room", "error")
        },
      }
    )
  }

  const handleCreateBed = (e: React.FormEvent) => {
    e.preventDefault()
    if (!selectedRoom) return
    if (!bedNumber.trim()) {
      setBedNumberError("Bed identifier/number is required")
      return
    }
    setBedNumberError("")

    createBedMutation.mutate(
      {
        id: genId(),
        room_id: selectedRoom.id,
        bed_number: bedNumber.trim(),
      },
      {
        onSuccess: () => {
          showToast("Bed registered successfully", "success")
          setIsBedOpen(false)
          setBedNumber("")
        },
        onError: (err) => {
          showToast(err.message || "Failed to register bed", "error")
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
    if (!allocBedId) {
      showToast("Please select a bed", "warning")
      return
    }

    createAllocationMutation.mutate(
      {
        id: genId(),
        student_id: allocStudentId.trim(),
        bed_id: allocBedId,
        mess_id: allocMessId || null,
      },
      {
        onSuccess: () => {
          showToast("Student assigned to hostel room bed", "success")
          setIsAllocOpen(false)
          setAllocStudentId("")
          setAllocBedId("")
          setAllocMessId("")
        },
        onError: (err) => {
          showToast(err.message || "Failed to allocate bed", "error")
        },
      }
    )
  }

  const handleDeleteAllocation = () => {
    if (!deleteTargetId) return
    deleteAllocationMutation.mutate(deleteTargetId, {
      onSuccess: () => {
        showToast("Allocation revoked successfully", "success")
        setDeleteTargetId(null)
      },
      onError: (err) => {
        showToast(err.message || "Failed to remove allocation", "error")
      },
    })
  }

  // Drawers Safe close
  const closeRoomDrawer = () => {
    if (isRoomFormDirty && !confirm("Unsaved changes will be lost. Close?")) return
    setIsRoomOpen(false)
    setRoomNumberError("")
  }

  const closeBedDrawer = () => {
    if (isBedFormDirty && !confirm("Unsaved changes will be lost. Close?")) return
    setIsBedOpen(false)
    setBedNumberError("")
  }

  // Column definitions
  const roomColumns = [
    {
      header: "Room Number",
      accessor: (r: any) => <span className="font-semibold text-slate-900 dark:text-slate-100">{r.room_number}</span>,
    },
    {
      header: "Total Capacity",
      accessor: (r: any) => <span>{r.capacity} beds</span>,
    },
    {
      header: "Actions",
      accessor: (r: any) => (
        <CrudActions
          onView={() => setSelectedRoom(r)}
          canEdit={false}
          canDelete={false}
        />
      ),
    },
  ]

  const allocationColumns = [
    {
      header: "Student ID",
      accessor: (a: any) => <span className="font-mono text-xs">{a.student_id}</span>,
    },
    {
      header: "Bed Reference ID",
      accessor: (a: any) => <span className="text-xs text-slate-500">{a.bed_id}</span>,
    },
    {
      header: "Dining Mess Plan",
      accessor: (a: any) => {
        const mess = messes.find((m) => m.id === a.mess_id)
        return <span>{mess ? mess.name : "None / Self Catering"}</span>
      },
    },
    {
      header: "Actions",
      accessor: (a: any) => (
        <Button size="sm" variant="ghost" className="text-red-600 hover:text-red-700 hover:bg-red-50" onClick={() => setDeleteTargetId(a.id)}>
          <Trash2 className="h-4 w-4" />
        </Button>
      ),
    },
  ]

  const messColumns = [
    {
      header: "Mess Hall Name",
      accessor: (m: any) => <span className="font-semibold text-slate-900 dark:text-slate-100">{m.name}</span>,
    },
    {
      header: "Max Seating Capacity",
      accessor: (m: any) => <span>{m.capacity} seats</span>,
    },
  ]

  // Filtered lists
  const filteredRooms = rooms.filter((r) =>
    r.room_number.toLowerCase().includes(searchQuery.toLowerCase())
  )
  const filteredAllocations = allocations.filter((a) =>
    a.student_id.toLowerCase().includes(searchQuery.toLowerCase())
  )

  // Total allocated beds count
  const occupiedCount = allocations.length
  const totalBedsCount = rooms.reduce((acc, curr) => acc + curr.capacity, 0)
  const occupancyRate = totalBedsCount > 0 ? Math.round((occupiedCount / totalBedsCount) * 100) : 0

  return (
    <>
      <OfflineBanner />
      <PageContainer>
        <PageHeader
          title="Hostel & Housing Management"
          description="Manage residential rooms, bed allocations, dining plans, and housing invoice collections."
          actions={
            <div className="flex gap-2">
              <Button
                size="sm"
                className="bg-indigo-600 text-white hover:bg-indigo-700"
                onClick={() => setIsRoomOpen(true)}
              >
                <PlusCircle className="mr-2 h-4 w-4" />
                Add Room
              </Button>
              <Button
                size="sm"
                variant="outline"
                onClick={() => setIsAllocOpen(true)}
              >
                <Users className="mr-2 h-4 w-4" />
                New Allocation
              </Button>
            </div>
          }
        />

        <Tabs value={activeTab} onValueChange={setActiveTab} className="space-y-6">
          <TabsList>
            <TabsTrigger value="occupancy">Occupancy Dashboard</TabsTrigger>
            <TabsTrigger value="rooms">Rooms & Beds</TabsTrigger>
            <TabsTrigger value="allocations">Allocations</TabsTrigger>
            <TabsTrigger value="mess">Mess & Dining</TabsTrigger>
            <TabsTrigger value="billing">Billing Summary</TabsTrigger>
          </TabsList>

          {/* Occupancy Dashboard */}
          <TabsContent value="occupancy" className="space-y-6">
            <div className="grid gap-4 sm:grid-cols-4">
              <Card className="bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800">
                <CardContent className="pt-4 flex items-center justify-between">
                  <div>
                    <span className="text-xs font-semibold text-slate-400">Total Rooms</span>
                    <p className="text-2xl font-bold text-slate-800 dark:text-slate-100 mt-0.5">{rooms.length}</p>
                  </div>
                  <Building2 className="h-8 w-8 text-indigo-500/80" />
                </CardContent>
              </Card>

              <Card className="bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800">
                <CardContent className="pt-4 flex items-center justify-between">
                  <div>
                    <span className="text-xs font-semibold text-slate-400">Total Beds Mapped</span>
                    <p className="text-2xl font-bold text-slate-800 dark:text-slate-100 mt-0.5">{totalBedsCount}</p>
                  </div>
                  <BedDouble className="h-8 w-8 text-emerald-500/80" />
                </CardContent>
              </Card>

              <Card className="bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800">
                <CardContent className="pt-4 flex items-center justify-between">
                  <div>
                    <span className="text-xs font-semibold text-slate-400">Occupied Beds</span>
                    <p className="text-2xl font-bold text-slate-800 dark:text-slate-100 mt-0.5">{occupiedCount}</p>
                  </div>
                  <Users className="h-8 w-8 text-indigo-600/80" />
                </CardContent>
              </Card>

              <Card className="bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800">
                <CardContent className="pt-4 flex items-center justify-between">
                  <div>
                    <span className="text-xs font-semibold text-slate-400">Occupancy Rate</span>
                    <p className="text-2xl font-bold text-slate-800 dark:text-slate-100 mt-0.5">{occupancyRate}%</p>
                  </div>
                  <div className="w-9 h-9 rounded-full bg-slate-100 dark:bg-slate-800 flex items-center justify-center font-bold text-xs text-indigo-600 dark:text-indigo-400">
                    %
                  </div>
                </CardContent>
              </Card>
            </div>

            {/* Visual Occupancy Graph (SVG) */}
            <Card className="bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800">
              <CardHeader>
                <CardTitle className="text-sm font-bold text-slate-800 dark:text-slate-200">Hostel Bed Occupancy Distribution</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="h-44 w-full flex items-end justify-between px-4 pb-2 pt-6">
                  {rooms.map((room) => {
                    const roomAllocations = allocations.filter((a) => a.bed_id.includes(room.id)).length
                    const pct = room.capacity > 0 ? (roomAllocations / room.capacity) * 100 : 0
                    return (
                      <div key={room.id} className="flex flex-col items-center flex-1 max-w-[80px]">
                        <span className="text-[10px] text-slate-500 font-bold mb-1.5">{roomAllocations}/{room.capacity}</span>
                        <div className="w-10 bg-slate-100 dark:bg-slate-800 h-28 rounded-t overflow-hidden flex items-end justify-center">
                          <div
                            className="w-full bg-gradient-to-t from-indigo-600 to-indigo-400 rounded-t transition-all"
                            style={{ height: `${pct || 5}%` }}
                          />
                        </div>
                        <span className="text-[10px] font-semibold text-slate-400 mt-2">Room {room.room_number}</span>
                      </div>
                    )
                  })}
                  {rooms.length === 0 && (
                    <div className="w-full text-center py-6 text-slate-500 text-xs">Register rooms to view distribution.</div>
                  )}
                </div>
              </CardContent>
            </Card>
          </TabsContent>

          {/* Rooms & Beds */}
          <TabsContent value="rooms" className="space-y-6">
            <CrudToolbar onSearch={setSearchQuery} searchPlaceholder="Search rooms..." canCreate={false} />
            <CrudTable
              columns={roomColumns}
              data={filteredRooms}
              isLoading={roomsLoading}
              error={roomsError ? roomsError.message : null}
              onRetry={refetchRooms}
              entityName="rooms"
            />

            {/* Room Bed Workspace Details */}
            {selectedRoom && (
              <Card className="bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800">
                <CardHeader className="pb-3 border-b border-slate-100 dark:border-slate-800 flex flex-row items-center justify-between">
                  <div className="flex items-center gap-2">
                    <Building2 className="h-5 w-5 text-indigo-500" />
                    <CardTitle className="text-sm font-bold text-slate-800 dark:text-slate-100">
                      Beds under Room {selectedRoom.room_number}
                    </CardTitle>
                  </div>
                  <Button variant="ghost" size="sm" onClick={() => setSelectedRoom(null)}>
                    <X className="h-4 w-4" />
                  </Button>
                </CardHeader>
                <CardContent className="pt-4">
                  <div className="flex justify-between items-center mb-4">
                    <span className="text-xs text-slate-500">Add bed tags to map allocations to this room.</span>
                    <Button size="sm" className="bg-indigo-600 text-white" onClick={() => setIsBedOpen(true)}>
                      <PlusCircle className="mr-1.5 h-4 w-4" /> Register Bed
                    </Button>
                  </div>

                  {bedsLoading ? (
                    <div className="h-10 bg-slate-100 dark:bg-slate-800 rounded animate-pulse" />
                  ) : beds.length === 0 ? (
                    <div className="text-center py-6 text-slate-500 text-xs border border-dashed rounded-lg">
                      No beds registered in this room.
                    </div>
                  ) : (
                    <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                      {beds.map((bed: any) => (
                        <div key={bed.id} className="p-3 border border-slate-200 dark:border-slate-800 rounded-lg text-center bg-slate-50 dark:bg-slate-800/40">
                          <BedDouble className="h-6 w-6 text-indigo-500 mx-auto mb-1.5" />
                          <span className="text-xs font-bold text-slate-700 dark:text-slate-200">Bed {bed.bed_number}</span>
                        </div>
                      ))}
                    </div>
                  )}
                </CardContent>
              </Card>
            )}
          </TabsContent>

          {/* Allocations */}
          <TabsContent value="allocations" className="space-y-6">
            <CrudToolbar onSearch={setSearchQuery} searchPlaceholder="Search allocations by student..." canCreate={false} />
            <CrudTable
              columns={allocationColumns}
              data={filteredAllocations}
              isLoading={allocationsLoading}
              error={allocationsError ? allocationsError.message : null}
              onRetry={refetchAllocations}
              entityName="allocations"
            />
          </TabsContent>

          {/* Mess & Dining */}
          <TabsContent value="mess" className="space-y-6">
            <div className="grid gap-6 md:grid-cols-3">
              <div className="md:col-span-2">
                <Card className="bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800">
                  <CardHeader>
                    <CardTitle className="text-sm font-bold text-slate-800 dark:text-slate-200">Dining Hall Status</CardTitle>
                  </CardHeader>
                  <CardContent>
                    <CrudTable
                      columns={messColumns}
                      data={messes}
                      isLoading={messesLoading}
                      entityName="messes"
                      onRetry={refetchMesses}
                    />
                  </CardContent>
                </Card>
              </div>

              {/* Weekly menu/meals schedule */}
              <Card className="bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800">
                <CardHeader className="pb-3 border-b border-slate-100 dark:border-slate-800">
                  <CardTitle className="text-sm font-bold text-slate-800 dark:text-slate-200 flex items-center">
                    <Utensils className="h-4 w-4 mr-2 text-indigo-500" /> Today&apos;s Mess Menu
                  </CardTitle>
                </CardHeader>
                <CardContent className="pt-4 space-y-3.5 text-xs">
                  <div className="pb-2 border-b border-slate-100 dark:border-slate-800">
                    <span className="font-bold text-indigo-600 dark:text-indigo-400">Breakfast (07:30 AM - 09:00 AM)</span>
                    <p className="text-slate-600 dark:text-slate-400 mt-1">Oatmeal, Scrambled Eggs, Whole Wheat Toast, Fresh Juice.</p>
                  </div>
                  <div className="pb-2 border-b border-slate-100 dark:border-slate-800">
                    <span className="font-bold text-indigo-600 dark:text-indigo-400">Lunch (12:30 PM - 02:00 PM)</span>
                    <p className="text-slate-600 dark:text-slate-400 mt-1">Grilled Chicken Salad, Lentil Soup, Steamed Rice, Yogurt.</p>
                  </div>
                  <div>
                    <span className="font-bold text-indigo-600 dark:text-indigo-400">Dinner (07:30 PM - 09:00 PM)</span>
                    <p className="text-slate-600 dark:text-slate-400 mt-1">Baked Salmon, Quinoa, Roasted Veggies, Herbal Tea.</p>
                  </div>
                </CardContent>
              </Card>
            </div>
          </TabsContent>

          {/* Billing Summary */}
          <TabsContent value="billing" className="space-y-6">
            <Card className="bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800">
              <CardHeader className="pb-3 border-b border-slate-100 dark:border-slate-800">
                <CardTitle className="text-sm font-bold text-slate-800 dark:text-slate-200">Active Housing Rent & Billing Ledger</CardTitle>
              </CardHeader>
              <CardContent className="pt-4">
                <div className="border border-slate-200 dark:border-slate-800 rounded-lg overflow-hidden text-xs">
                  <table className="w-full text-left border-collapse">
                    <thead>
                      <tr className="bg-slate-50 dark:bg-slate-800/50 text-slate-500 font-semibold border-b border-slate-200 dark:border-slate-800">
                        <th className="p-3">Reference invoice</th>
                        <th className="p-3">Billing Cycle</th>
                        <th className="p-3">Amount Due</th>
                        <th className="p-3">Status</th>
                        <th className="p-3">Action</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                      <tr>
                        <td className="p-3 font-mono">INV-HST-2910-1</td>
                        <td className="p-3">July 2026</td>
                        <td className="p-3 font-semibold">$350.00</td>
                        <td className="p-3"><Badge className="bg-amber-50 text-amber-700 dark:bg-amber-950/20 dark:text-amber-400">PENDING</Badge></td>
                        <td className="p-3">
                          <Button size="sm" className="bg-indigo-600 text-white" onClick={() => showToast("Simulating payment of INV-HST-2910-1...", "info")}>
                            <CreditCard className="h-3 w-3 mr-1" /> Pay Rent
                          </Button>
                        </td>
                      </tr>
                      <tr>
                        <td className="p-3 font-mono">INV-HST-2909-4</td>
                        <td className="p-3">June 2026</td>
                        <td className="p-3 font-semibold">$350.00</td>
                        <td className="p-3"><Badge className="bg-emerald-50 text-emerald-700 dark:bg-emerald-950/20 dark:text-emerald-400">PAID</Badge></td>
                        <td className="p-3"><span className="text-slate-400">Receipt Issued</span></td>
                      </tr>
                    </tbody>
                  </table>
                </div>
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>

        {/* ── Add Room Drawer ── */}
        <CrudDrawer
          isOpen={isRoomOpen}
          onClose={closeRoomDrawer}
          title="Add Hostel Room"
          isSubmitting={createRoomMutation.isPending}
          onSubmit={handleCreateRoom}
        >
          <div className="space-y-1.5">
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">
              Room Number / Name <span className="text-red-500">*</span>
            </label>
            <Input
              value={roomNumber}
              onChange={(e) => setRoomNumber(e.target.value)}
              placeholder="e.g. 101-A"
              autoFocus
            />
          </div>

          <div className="space-y-1.5">
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">
              Room Bed Capacity <span className="text-red-500">*</span>
            </label>
            <Input
              value={roomCapacity}
              onChange={(e) => setRoomCapacity(e.target.value)}
              placeholder="e.g. 4"
              type="number"
            />
          </div>

          {roomNumberError && (
            <p className="text-xs text-red-600 dark:text-red-400" role="alert">{roomNumberError}</p>
          )}
        </CrudDrawer>

        {/* ── Add Bed Drawer ── */}
        <CrudDrawer
          isOpen={isBedOpen}
          onClose={closeBedDrawer}
          title="Register Bed Slot"
          description={selectedRoom ? `Add bed to Room ${selectedRoom.room_number}` : ""}
          isSubmitting={createBedMutation.isPending}
          onSubmit={handleCreateBed}
        >
          <div className="space-y-1.5">
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">
              Bed Identifier / Number <span className="text-red-500">*</span>
            </label>
            <Input
              value={bedNumber}
              onChange={(e) => setBedNumber(e.target.value)}
              placeholder="e.g. Bed-1"
              autoFocus
            />
          </div>

          {bedNumberError && (
            <p className="text-xs text-red-600 dark:text-red-400" role="alert">{bedNumberError}</p>
          )}
        </CrudDrawer>

        {/* ── New Allocation Drawer ── */}
        <CrudDrawer
          isOpen={isAllocOpen}
          onClose={() => setIsAllocOpen(false)}
          title="New Bed & Mess Allocation"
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
              placeholder="e.g. std_98210"
              autoFocus
            />
          </div>

          <div className="space-y-1.5">
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">
              Bed ID / Tag <span className="text-red-500">*</span>
            </label>
            <Input
              value={allocBedId}
              onChange={(e) => setAllocBedId(e.target.value)}
              placeholder="e.g. bed_id"
            />
          </div>

          <SelectInput
            id="alloc-mess"
            label="Mess Dining Selection (Optional)"
            value={allocMessId}
            onChange={(e) => setAllocMessId(e.target.value)}
            options={[
              { value: "", label: "-- None / Self Catering --" },
              ...messes.map((m) => ({ value: m.id, label: m.name })),
            ]}
          />
        </CrudDrawer>

        {/* De-allocate confirmation dialog */}
        <CrudDeleteDialog
          isOpen={deleteTargetId !== null}
          onClose={() => setDeleteTargetId(null)}
          onConfirm={handleDeleteAllocation}
          entityName="allocation"
          entityLabel={deleteTargetId || ""}
        />


        {toast && (
          <Toast message={toast.message} type={toast.type} onClose={() => setToast(null)} />
        )}
      </PageContainer>
    </>
  )
}
