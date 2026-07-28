"use client"

import * as React from "react"
import {
  PageContainer,
  PageHeader,
  SearchBar,
  DataTable,
  Button,
  Badge,
  Tabs,
  TabsList,
  TabsTrigger,
  TabsContent,
  Card,
  KPICard,
  Modal,
  Input,
  SelectInput,
  Spinner,
  ErrorState,
  EmptyState
} from "../../../components/ui"
import { useAuth } from "../../../context/AuthContext"
import { enterpriseFetch } from "../../../lib/api-client"
import { 
  Search, Bell, Calendar, BookOpen, FileText, Users, CreditCard, Home, ShieldAlert, CheckCircle, Clock,
  UserPlus, Truck, Briefcase, XCircle, AlertCircle, AlertTriangle 
} from "lucide-react"

// --- TYPES ---
interface DashboardData {
  totalStudents: number
  staffCount: number
  openAdmissions: number
  pendingFees: number
  libraryBooks: number
  availableBeds: number
}

// --- SUB-COMPONENTS ---

function DashboardTab() {
  const [data, setData] = React.useState<DashboardData | null>(null)
  const [loading, setLoading] = React.useState(true)
  const [error, setError] = React.useState<string | null>(null)

  const loadData = React.useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const [
        studRes, 
        hrRes, 
        admRes, 
        invRes, 
        booksRes, 
        bedsRes
      ] = await Promise.allSettled([
        enterpriseFetch('/api/v1/students/search?limit=1'),
        enterpriseFetch('/api/v1/hr/employees'),
        enterpriseFetch('/api/v1/admissions/applicants/search?status=PENDING&limit=1'),
        enterpriseFetch('/finance/v2/ar/invoices?status=PENDING'),
        enterpriseFetch('/api/v1/library/books?campus_id=default_campus'),
        enterpriseFetch('/hostel/beds/available')
      ])

      const totalStudents = studRes.status === 'fulfilled' && studRes.value.success && studRes.value.data ? ((studRes.value.data as any).total || (studRes.value.data as any).items?.length || 0) : 0
      const staffCount = hrRes.status === 'fulfilled' && hrRes.value.success && hrRes.value.data ? ((hrRes.value.data as any).items?.length || (hrRes.value.data as any).length || 0) : 0
      const openAdmissions = admRes.status === 'fulfilled' && admRes.value.success && admRes.value.data ? ((admRes.value.data as any).total || (admRes.value.data as any).items?.length || 0) : 0
      
      let pendingFees = 0
      if (invRes.status === 'fulfilled') {
        const invoices = invRes.status === 'fulfilled' && invRes.value.success && invRes.value.data ? ((invRes.value.data as any).items || invRes.value.data || []) : []
        pendingFees = invoices.reduce((acc: number, inv: any) => acc + (Number(inv.amount) || 0), 0)
      }

      const libraryBooks = booksRes.status === 'fulfilled' && booksRes.value.success && booksRes.value.data ? ((booksRes.value.data as any).total || (booksRes.value.data as any).items?.length || (booksRes.value.data as any).length || 0) : 0
      const availableBeds = bedsRes.status === 'fulfilled' && bedsRes.value.success && bedsRes.value.data ? ((bedsRes.value.data as any).total || (bedsRes.value.data as any).count || (bedsRes.value.data as any).length || 0) : 0

      setData({
        totalStudents,
        staffCount,
        openAdmissions,
        pendingFees,
        libraryBooks,
        availableBeds
      })
    } catch (err: any) {
      setError(err.message || 'Failed to load dashboard data')
    } finally {
      setLoading(false)
    }
  }, [])

  React.useEffect(() => {
    loadData()
  }, [loadData])

  if (loading) {
    return <div className="flex justify-center p-12"><Spinner className="h-8 w-8 text-blue-500" /></div>
  }
  if (error) {
    return <ErrorState title="Dashboard Error" message={error} onRetry={loadData} />
  }
  if (!data) return null

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
      <KPICard title="Total Students" value={data.totalStudents.toString()} description="Active enrolled" trend={{ value: "+2% yoy", isPositive: true }} />
      <KPICard title="Staff Count" value={data.staffCount.toString()} description="Total employees" trend={{ value: "+0%", isPositive: true }} />
      <KPICard title="Open Admissions" value={data.openAdmissions.toString()} description="Pending applications" trend={{ value: "+15% mth", isPositive: true }} />
      <KPICard title="Pending Fees" value={`₹${data.pendingFees.toLocaleString()}`} description="Outstanding collection" trend={{ value: "+0%", isPositive: true }} />
      <KPICard title="Library Books" value={data.libraryBooks.toString()} description="Catalog items" trend={{ value: "+0%", isPositive: true }} />
      <KPICard title="Hostel Beds" value={data.availableBeds.toString()} description="Available occupancy" trend={{ value: "+0%", isPositive: true }} />
    </div>
  )
}

function AdmissionsTab() {
  const [applicants, setApplicants] = React.useState<any[]>([])
  const [loading, setLoading] = React.useState(true)
  const [error, setError] = React.useState<string | null>(null)
  const [statusFilter, setStatusFilter] = React.useState('ALL')
  const [searchQuery, setSearchQuery] = React.useState('')
  const [processingId, setProcessingId] = React.useState<string | null>(null)
  const [selectedApplicant, setSelectedApplicant] = React.useState<any>(null)
  const [actionModal, setActionModal] = React.useState<'APPROVE' | 'REJECT' | 'WAITLIST' | null>(null)

  const loadData = React.useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const q = encodeURIComponent(searchQuery)
      const st = statusFilter !== 'ALL' ? statusFilter : ''
      const res = await enterpriseFetch<any>(`/api/v1/admissions/applicants/search?q=${q}&status=${st}&skip=0&limit=50`)
      setApplicants(res.success && res.data ? ((res.data as any).items || (res.data as any) || []) : [])
    } catch (err: any) {
      setError(err.message || 'Failed to load admissions')
    } finally {
      setLoading(false)
    }
  }, [searchQuery, statusFilter])

  React.useEffect(() => {
    loadData()
  }, [loadData])

  const handleAction = async () => {
    if (!selectedApplicant || !actionModal) return
    setProcessingId(selectedApplicant.id)
    try {
      const actionMap = {
        'APPROVE': 'approve',
        'REJECT': 'reject',
        'WAITLIST': 'waitlist'
      }
      await enterpriseFetch(`/api/v1/admissions/applicants/${selectedApplicant.id}/${actionMap[actionModal]}`, {
        method: 'POST'
      })
      await loadData()
    } catch (err: any) {
      alert(`Action failed: ${err.message}`)
    } finally {
      setProcessingId(null)
      setActionModal(null)
      setSelectedApplicant(null)
    }
  }

  const columns = [
    { header: "Applicant Name", accessor: (item: any) => `${item.first_name} ${item.last_name}` },
    { header: "Email", accessor: (item: any) => item.email || '-' },
    { header: "Applied Grade", accessor: (item: any) => item.applied_grade || '-' },
    { 
      header: "Status", 
      accessor: (item: any) => {
        let variant: any = "secondary"
        if (item.status === 'APPROVED') variant = "success"
        if (item.status === 'REJECTED') variant = "error"
        if (item.status === 'PENDING' || item.status === 'SUBMITTED') variant = "warning"
        return <Badge variant={variant}>{item.status}</Badge>
      }
    },
    {
      header: "Actions",
      accessor: (item: any) => (
        <div className="flex gap-2">
          <Button 
            size="sm" 
            variant="outline" 
            disabled={item.status === 'APPROVED' || processingId === item.id}
            onClick={() => { setSelectedApplicant(item); setActionModal('APPROVE') }}
          >
            Approve
          </Button>
          <Button 
            size="sm" 
            variant="outline"
            className="text-red-600 hover:text-red-700 hover:bg-red-50"
            disabled={item.status === 'REJECTED' || processingId === item.id}
            onClick={() => { setSelectedApplicant(item); setActionModal('REJECT') }}
          >
            Reject
          </Button>
        </div>
      )
    }
  ]

  return (
    <div className="space-y-4">
      <div className="flex flex-col sm:flex-row gap-4 justify-between bg-white dark:bg-slate-900 p-4 rounded-lg border border-slate-200 dark:border-slate-800">
        <SearchBar value={searchQuery} onChange={(e) => setSearchQuery(e.target.value)} placeholder="Search applicants..." />
        <select 
          className="px-3 py-2 border rounded-md dark:bg-slate-800 dark:border-slate-700"
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
        >
          <option value="ALL">All Statuses</option>
          <option value="PENDING">Pending</option>
          <option value="SUBMITTED">Submitted</option>
          <option value="VERIFIED">Verified</option>
          <option value="APPROVED">Approved</option>
          <option value="REJECTED">Rejected</option>
          <option value="WAITLISTED">Waitlisted</option>
        </select>
      </div>

      {error ? (
        <ErrorState title="Error" message={error} onRetry={loadData} />
      ) : (
        <DataTable columns={columns} data={applicants} isLoading={loading} />
      )}
      
      {!loading && !error && applicants.length === 0 && (
        <EmptyState title="No applicants found" description="Try adjusting your filters" icon={UserPlus} />
      )}

      <Modal isOpen={!!actionModal} onClose={() => { setActionModal(null); setSelectedApplicant(null) }} title={`Confirm ${actionModal}`}>
        <div className="p-4 space-y-4">
          <p>Are you sure you want to <strong>{actionModal?.toLowerCase()}</strong> {selectedApplicant?.first_name} {selectedApplicant?.last_name}?</p>
          <div className="flex justify-end gap-3 pt-4">
            <Button variant="outline" onClick={() => setActionModal(null)}>Cancel</Button>
            <Button 
              className={actionModal === 'REJECT' ? 'bg-red-600 hover:bg-red-700 text-white' : 'bg-green-600 hover:bg-green-700 text-white'} 
              onClick={handleAction}
              disabled={!!processingId}
            >
              {processingId ? 'Processing...' : 'Confirm'}
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  )
}

function StaffTab() {
  const [employees, setEmployees] = React.useState<any[]>([])
  const [loading, setLoading] = React.useState(true)
  const [error, setError] = React.useState<string | null>(null)
  
  const [isHireModalOpen, setIsHireModalOpen] = React.useState(false)
  const [hireForm, setHireForm] = React.useState({ first_name: '', last_name: '', email: '', department: '', designation: '' })
  const [hireLoading, setHireLoading] = React.useState(false)

  const loadData = React.useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await enterpriseFetch<any>('/api/v1/hr/employees')
      setEmployees(res.success && res.data ? ((res.data as any).items || (res.data as any) || []) : [])
    } catch (err: any) {
      setError(err.message || 'Failed to load staff list')
    } finally {
      setLoading(false)
    }
  }, [])

  React.useEffect(() => {
    loadData()
  }, [loadData])

  const handleHireSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setHireLoading(true)
    try {
      await enterpriseFetch('/api/v1/hr/employees', {
        method: 'POST',
        body: JSON.stringify(hireForm)
      })
      setIsHireModalOpen(false)
      setHireForm({ first_name: '', last_name: '', email: '', department: '', designation: '' })
      await loadData()
    } catch (err: any) {
      alert(err.message || 'Failed to hire employee')
    } finally {
      setHireLoading(false)
    }
  }

  const columns = [
    { header: "Name", accessor: (item: any) => `${item.first_name} ${item.last_name}` },
    { header: "Email", accessor: (item: any) => item.email || '-' },
    { header: "Department", accessor: (item: any) => item.department || '-' },
    { header: "Designation", accessor: (item: any) => item.designation || '-' },
    { 
      header: "Status", 
      accessor: (item: any) => (
        <Badge variant={item.status === 'ACTIVE' ? 'success' : 'secondary'}>{item.status || 'ACTIVE'}</Badge>
      )
    },
  ]

  return (
    <div className="space-y-4">
      <div className="flex justify-end">
        <Button onClick={() => setIsHireModalOpen(true)} className="bg-blue-600 hover:bg-blue-700 text-white">
          <UserPlus className="mr-2 h-4 w-4" /> Hire Employee
        </Button>
      </div>

      {error ? (
        <ErrorState title="Error" message={error} onRetry={loadData} />
      ) : (
        <DataTable columns={columns} data={employees} isLoading={loading} />
      )}
      
      {!loading && !error && employees.length === 0 && (
        <EmptyState title="No staff members found" description="Hire employees to get started" icon={Briefcase} />
      )}

      <Modal isOpen={isHireModalOpen} onClose={() => !hireLoading && setIsHireModalOpen(false)} title="Hire New Employee">
        <form onSubmit={handleHireSubmit} className="space-y-4 p-4">
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium mb-1">First Name</label>
              <Input 
                value={hireForm.first_name} 
                onChange={(e) => setHireForm({...hireForm, first_name: e.target.value})} 
                required 
              />
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">Last Name</label>
              <Input 
                value={hireForm.last_name} 
                onChange={(e) => setHireForm({...hireForm, last_name: e.target.value})} 
                required 
              />
            </div>
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Email</label>
            <Input 
              type="email"
              value={hireForm.email} 
              onChange={(e) => setHireForm({...hireForm, email: e.target.value})} 
              required 
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Department</label>
            <Input 
              value={hireForm.department} 
              onChange={(e) => setHireForm({...hireForm, department: e.target.value})} 
              required 
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Designation</label>
            <Input 
              value={hireForm.designation} 
              onChange={(e) => setHireForm({...hireForm, designation: e.target.value})} 
              required 
            />
          </div>
          <div className="flex justify-end gap-3 pt-4 border-t">
            <Button type="button" variant="outline" onClick={() => setIsHireModalOpen(false)}>Cancel</Button>
            <Button type="submit" disabled={hireLoading} className="bg-blue-600 hover:bg-blue-700 text-white">
              {hireLoading ? 'Hiring...' : 'Hire Employee'}
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  )
}

function FeeCollectionTab() {
  const [invoices, setInvoices] = React.useState<any[]>([])
  const [loading, setLoading] = React.useState(true)
  const [error, setError] = React.useState<string | null>(null)
  const [statusFilter, setStatusFilter] = React.useState('ALL')

  const loadData = React.useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const st = statusFilter !== 'ALL' ? `?status=${statusFilter}` : ''
      const res = await enterpriseFetch<any>(`/finance/v2/ar/invoices${st}`)
      setInvoices(res.success && res.data ? ((res.data as any).items || (res.data as any) || []) : [])
    } catch (err: any) {
      setError(err.message || 'Failed to load invoices')
    } finally {
      setLoading(false)
    }
  }, [statusFilter])

  React.useEffect(() => {
    loadData()
  }, [loadData])

  const totalAmount = invoices.reduce((sum, inv) => sum + (Number(inv.amount) || 0), 0)

  const columns = [
    { header: "Invoice ID", accessor: (item: any) => <span className="font-mono text-sm">{item.id?.substring(0, 8)}...</span> },
    { header: "Debtor ID", accessor: (item: any) => item.debtor_id },
    { header: "Amount", accessor: (item: any) => `₹${Number(item.amount || 0).toLocaleString()}` },
    { 
      header: "Status", 
      accessor: (item: any) => {
        let variant: any = "secondary"
        if (item.status === 'PAID') variant = "success"
        if (item.status === 'OVERDUE') variant = "error"
        if (item.status === 'PENDING' || item.status === 'ISSUED') variant = "warning"
        return <Badge variant={variant}>{item.status}</Badge>
      }
    },
    { header: "Issued", accessor: (item: any) => item.issued_date ? new Date(item.issued_date).toLocaleDateString() : '-' },
    { header: "Due", accessor: (item: any) => item.due_date ? new Date(item.due_date).toLocaleDateString() : '-' },
  ]

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
        <div className="bg-white dark:bg-slate-900 p-4 rounded-lg border border-slate-200 dark:border-slate-800 flex items-center justify-between">
          <div>
            <p className="text-sm text-slate-500">Filtered Total</p>
            <p className="text-2xl font-bold">₹{totalAmount.toLocaleString()}</p>
          </div>
          <FileText className="text-blue-500 h-8 w-8" />
        </div>
      </div>

      <div className="flex flex-col sm:flex-row gap-4 justify-between bg-white dark:bg-slate-900 p-4 rounded-lg border border-slate-200 dark:border-slate-800">
        <select 
          className="px-3 py-2 border rounded-md dark:bg-slate-800 dark:border-slate-700 min-w-[200px]"
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
        >
          <option value="ALL">All Statuses</option>
          <option value="DRAFT">Draft</option>
          <option value="ISSUED">Issued / Pending</option>
          <option value="PAID">Paid</option>
          <option value="OVERDUE">Overdue</option>
          <option value="CANCELLED">Cancelled</option>
        </select>
      </div>

      {error ? (
        <ErrorState title="Error" message={error} onRetry={loadData} />
      ) : (
        <DataTable columns={columns} data={invoices} isLoading={loading} />
      )}
      
      {!loading && !error && invoices.length === 0 && (
        <EmptyState title="No invoices found" description="Try adjusting your filters" icon={FileText} />
      )}
    </div>
  )
}

function AttendanceTab() {
  const [records, setRecords] = React.useState<any[]>([])
  const [loading, setLoading] = React.useState(true)
  const [error, setError] = React.useState<string | null>(null)
  
  const loadData = React.useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await enterpriseFetch<any>('/api/v1/attendance/records?limit=100')
      setRecords(res.success && res.data ? ((res.data as any).items || (res.data as any) || []) : [])
    } catch (err: any) {
      setError(err.message || 'Failed to load attendance')
    } finally {
      setLoading(false)
    }
  }, [])

  React.useEffect(() => {
    loadData()
  }, [loadData])

    const columns = [
    { header: "Person ID", accessor: (item: any) => item.person_id },
    { header: "Type", accessor: (item: any) => item.person_type },
    { header: "Date", accessor: (item: any) => item.date ? new Date(item.date).toLocaleDateString() : '-' },
    { 
      header: "Status", 
      accessor: (item: any) => (
        <Badge variant={item.status === 'PRESENT' ? 'success' : (item.status === 'ABSENT' ? 'destructive' : 'secondary')}>
          {item.status}
        </Badge>
      )
    }
  ]

  return (
    <div className="space-y-4">
      {error ? (
        <ErrorState title="Error" message={error} onRetry={loadData} />
      ) : (
        <DataTable columns={columns} data={records} isLoading={loading} />
      )}
      {!loading && !error && records.length === 0 && (
        <EmptyState title="No attendance records" description="Check back later" icon={CheckCircle} />
      )}
    </div>
  )
}

function LibraryTab() {
  const [books, setBooks] = React.useState<any[]>([])
  const [loading, setLoading] = React.useState(true)
  const [error, setError] = React.useState<string | null>(null)

  const loadData = React.useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await enterpriseFetch<any>('/api/v1/library/books?campus_id=default_campus')
      setBooks(res.success && res.data ? ((res.data as any).items || (res.data as any) || []) : [])
    } catch (err: any) {
      setError(err.message || 'Failed to load books')
    } finally {
      setLoading(false)
    }
  }, [])

  React.useEffect(() => {
    loadData()
  }, [loadData])

  const columns = [
    { header: "Title", accessor: (item: any) => item.title },
    { header: "Author", accessor: (item: any) => item.author || '-' },
    { header: "ISBN", accessor: (item: any) => item.isbn || '-' },
    { header: "Available Copies", accessor: (item: any) => item.available_copies ?? '-' }
  ]

  return (
    <div className="space-y-4">
      {error ? (
        <ErrorState title="Error" message={error} onRetry={loadData} />
      ) : (
        <DataTable columns={columns} data={books} isLoading={loading} />
      )}
      {!loading && !error && books.length === 0 && (
        <EmptyState title="No books found" description="The library is empty" icon={BookOpen} />
      )}
    </div>
  )
}

function TransportTab() {
  const [vehicles, setVehicles] = React.useState<any[]>([])
  const [loading, setLoading] = React.useState(true)
  const [error, setError] = React.useState<string | null>(null)

  const loadData = React.useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await enterpriseFetch<any>('/api/v1/transport/vehicles?campus_id=default_campus')
      setVehicles(res.success && res.data ? ((res.data as any).items || (res.data as any) || []) : [])
    } catch (err: any) {
      setError(err.message || 'Failed to load vehicles')
    } finally {
      setLoading(false)
    }
  }, [])

  React.useEffect(() => {
    loadData()
  }, [loadData])

  const columns = [
    { header: "Plate Number", accessor: (item: any) => item.plate_number },
    { header: "Capacity", accessor: (item: any) => item.capacity || '-' },
    { header: "Status", accessor: (item: any) => <Badge variant="secondary">{item.status || 'ACTIVE'}</Badge> }
  ]

  return (
    <div className="space-y-4">
      {error ? (
        <ErrorState title="Error" message={error} onRetry={loadData} />
      ) : (
        <DataTable columns={columns} data={vehicles} isLoading={loading} />
      )}
      {!loading && !error && vehicles.length === 0 && (
        <EmptyState title="No vehicles found" description="Fleet is empty" icon={Truck} />
      )}
    </div>
  )
}

function HostelTab() {
  const [allocations, setAllocations] = React.useState<any[]>([])
  const [loading, setLoading] = React.useState(true)
  const [error, setError] = React.useState<string | null>(null)

  const loadData = React.useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await enterpriseFetch<any>('/hostel/allocations/history/all')
      setAllocations(res.success && res.data ? ((res.data as any).items || (res.data as any) || []) : [])
    } catch (err: any) {
      setError(err.message || 'Failed to load hostel allocations')
    } finally {
      setLoading(false)
    }
  }, [])

  React.useEffect(() => {
    loadData()
  }, [loadData])

  const columns = [
    { header: "Student ID", accessor: (item: any) => item.student_id },
    { header: "Room", accessor: (item: any) => item.room_id },
    { header: "Status", accessor: (item: any) => <Badge variant="secondary">{item.status || 'ALLOCATED'}</Badge> }
  ]

  return (
    <div className="space-y-4">
      {error ? (
        <ErrorState title="Error" message={error} onRetry={loadData} />
      ) : (
        <DataTable columns={columns} data={allocations} isLoading={loading} />
      )}
      {!loading && !error && allocations.length === 0 && (
        <EmptyState title="No allocations found" description="No active residents" icon={Home} />
      )}
    </div>
  )
}

function InventoryTab() {
  const [items, setItems] = React.useState<any[]>([])
  const [loading, setLoading] = React.useState(true)
  const [error, setError] = React.useState<string | null>(null)

  const loadData = React.useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await enterpriseFetch<any>('/inventory/items/low-stock')
      setItems(res.success && res.data ? ((res.data as any).items || (res.data as any) || []) : [])
    } catch (err: any) {
      setError(err.message || 'Failed to load low stock inventory')
    } finally {
      setLoading(false)
    }
  }, [])

  React.useEffect(() => {
    loadData()
  }, [loadData])

  const columns = [
    { header: "Item Name", accessor: (item: any) => item.name },
    { header: "SKU", accessor: (item: any) => item.sku || '-' },
    { header: "Quantity Left", accessor: (item: any) => item.quantity || '0' },
    { header: "Reorder Level", accessor: (item: any) => item.reorder_level || '-' }
  ]

  return (
    <div className="space-y-4">
      <div className="p-4 bg-yellow-50 dark:bg-yellow-900/20 border border-yellow-200 dark:border-yellow-800 rounded-lg flex items-start gap-3">
        <AlertTriangle className="h-5 w-5 text-yellow-600 dark:text-yellow-500 mt-0.5 flex-shrink-0" />
        <div>
          <h4 className="font-semibold text-yellow-800 dark:text-yellow-400">Low Stock Alert</h4>
          <p className="text-sm text-yellow-700 dark:text-yellow-500">The items below have reached or fallen below their designated reorder levels.</p>
        </div>
      </div>
      
      {error ? (
        <ErrorState title="Error" message={error} onRetry={loadData} />
      ) : (
        <DataTable columns={columns} data={items} isLoading={loading} />
      )}
      {!loading && !error && items.length === 0 && (
        <EmptyState title="Inventory levels healthy" description="No low stock items found" icon={CheckCircle} />
      )}
    </div>
  )
}

function NotificationsTab() {
  const { user } = useAuth()
  const [notifications, setNotifications] = React.useState<any[]>([])
  const [announcements, setAnnouncements] = React.useState<any[]>([])
  const [loading, setLoading] = React.useState(true)
  const [error, setError] = React.useState<string | null>(null)

  const loadData = React.useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const [notifRes, annRes] = await Promise.allSettled([
        enterpriseFetch(`/api/v1/communication/notifications/${user?.id || 'default'}`),
        enterpriseFetch(`/api/v1/communication/announcements?campus_id=default_campus`)
      ])
      
      if (notifRes.status === 'fulfilled' && notifRes.value.success && notifRes.value.data) {
        const d = notifRes.value.data as any
        setNotifications(d.items || d || [])
      }
      if (annRes.status === 'fulfilled' && annRes.value.success && annRes.value.data) {
        const d = annRes.value.data as any
        setAnnouncements(d.items || d || [])
      }
      
    } catch (err: any) {
      setError(err.message || 'Failed to load communications')
    } finally {
      setLoading(false)
    }
  }, [user?.id])

  React.useEffect(() => {
    loadData()
  }, [loadData])

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
      <Card className="p-4 flex flex-col h-[500px]">
        <h3 className="font-semibold text-lg mb-4 flex items-center"><AlertCircle className="h-5 w-5 mr-2" /> Recent Notifications</h3>
        <div className="overflow-y-auto flex-1 pr-2">
          {loading ? <div className="flex justify-center p-8"><Spinner className="h-6 w-6" /></div> : null}
          {error ? <div className="text-red-500 p-4">{error}</div> : null}
          {!loading && !error && notifications.length === 0 && <p className="text-slate-500 p-4 text-center">No new notifications</p>}
          <div className="space-y-3">
            {notifications.map((n, i) => (
              <div key={i} className="p-3 bg-slate-50 dark:bg-slate-800 rounded-md border border-slate-100 dark:border-slate-700">
                <p className="text-sm font-medium">{n.title || 'Notification'}</p>
                <p className="text-xs text-slate-500 mt-1">{n.message || n.content}</p>
                <p className="text-xs text-slate-400 mt-2">{n.created_at ? new Date(n.created_at).toLocaleString() : ''}</p>
              </div>
            ))}
          </div>
        </div>
      </Card>
      
      <Card className="p-4 flex flex-col h-[500px]">
        <div className="flex justify-between items-center mb-4">
          <h3 className="font-semibold text-lg flex items-center"><FileText className="h-5 w-5 mr-2" /> Announcements</h3>
          <Button size="sm" variant="outline">New Announcement</Button>
        </div>
        <div className="overflow-y-auto flex-1 pr-2">
          {loading ? <div className="flex justify-center p-8"><Spinner className="h-6 w-6" /></div> : null}
          {!loading && !error && announcements.length === 0 && <p className="text-slate-500 p-4 text-center">No active announcements</p>}
          <div className="space-y-3">
            {announcements.map((a, i) => (
              <div key={i} className="p-3 bg-slate-50 dark:bg-slate-800 rounded-md border border-slate-100 dark:border-slate-700">
                <p className="text-sm font-medium">{a.title}</p>
                <p className="text-xs text-slate-500 mt-1 line-clamp-2">{a.content}</p>
                <div className="flex justify-between mt-2 items-center">
                  <Badge variant="secondary" className="text-[10px] px-1 py-0">{a.target_audience || 'ALL'}</Badge>
                  <p className="text-[10px] text-slate-400">{a.published_date ? new Date(a.published_date).toLocaleDateString() : ''}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </Card>
    </div>
  )
}


// --- MAIN PAGE ---

export default function PrincipalPortalPage() {
  const { user } = useAuth()
  const [activeTab, setActiveTab] = React.useState('dashboard')

  const TABS = [
    { id: 'dashboard', label: 'Dashboard' },
    { id: 'attendance', label: 'Attendance' },
    { id: 'admissions', label: 'Admissions' },
    { id: 'fees', label: 'Fee Collection' },
    { id: 'staff', label: 'Staff (HR)' },
    { id: 'library', label: 'Library' },
    { id: 'transport', label: 'Transport' },
    { id: 'hostel', label: 'Hostel' },
    { id: 'inventory', label: 'Inventory' },
    { id: 'notifications', label: 'Reports & Notifications' }
  ]

  return (
    <PageContainer>
      <PageHeader 
        title="Principal Portal" 
        description={`Welcome back, ${user?.name || 'Principal'}. Here is your school-wide overview.`}
      />

      <div className="mb-6 overflow-x-auto border-b border-slate-200 dark:border-slate-800 pb-1">
        <Tabs value={activeTab} onValueChange={setActiveTab}>
          <TabsList className="flex space-x-2 border-b bg-transparent border-slate-200 dark:border-slate-800 rounded-none h-auto p-0 overflow-x-auto justify-start">
            {TABS.map(t => (
              <TabsTrigger
                key={t.id}
                value={t.id}
                className="border-b-2 border-transparent px-4 py-2 text-sm font-medium text-slate-500 hover:text-slate-700 data-[state=active]:border-indigo-600 data-[state=active]:text-indigo-600 bg-transparent rounded-none shadow-none"
              >
                {t.label}
              </TabsTrigger>
            ))}
          </TabsList>
        </Tabs>
      </div>

      <div className="min-h-[500px]">
        {activeTab === 'dashboard' && <DashboardTab />}
        {activeTab === 'attendance' && <AttendanceTab />}
        {activeTab === 'admissions' && <AdmissionsTab />}
        {activeTab === 'fees' && <FeeCollectionTab />}
        {activeTab === 'staff' && <StaffTab />}
        {activeTab === 'library' && <LibraryTab />}
        {activeTab === 'transport' && <TransportTab />}
        {activeTab === 'hostel' && <HostelTab />}
        {activeTab === 'inventory' && <InventoryTab />}
        {activeTab === 'notifications' && <NotificationsTab />}
      </div>
    </PageContainer>
  )
}
