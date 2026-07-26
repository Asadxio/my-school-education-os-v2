"use client"

import * as React from "react"
import {
  PageContainer,
  PageHeader,
  SearchBar,
  DataTable,
  Button,
  Badge,
  Drawer,
  Input,
  Spinner,
  Toast,
  Card,
  CardContent,
  Tabs,
  TabsList,
  TabsTrigger,
  TabsContent
} from "../../../components/ui"
import { 
  PlusCircle, 
  X, 
  Edit, 
  Trash2, 
  Receipt, 
  DollarSign, 
  UserCheck, 
  Plus, 
  ArrowRight,
  TrendingUp
} from "lucide-react"
import { enterpriseFetch } from "../../../lib/api-client"

interface FeeCategory {
  id: string
  name: string
  description: string
  created_at: string
}

interface FeePlan {
  id: string
  name: string
  description: string
  total_amount: number
  academic_year_id: string
  created_at: string
}

interface CategorySearchResponse {
  items: FeeCategory[]
  total: number
  skip: number
  limit: number
  has_more: boolean
}

export default function FinancePage() {
  const [categories, setCategories] = React.useState<FeeCategory[]>([])
  const [totalCount, setTotalCount] = React.useState(0)
  const [searchQuery, setSearchQuery] = React.useState("")
  const [currentPage, setCurrentPage] = React.useState(1)
  const [isLoading, setIsLoading] = React.useState(false)

  // Fee Plans states
  const [feePlans, setFeePlans] = React.useState<FeePlan[]>([])
  const [isPlansLoading, setIsPlansLoading] = React.useState(false)

  // Modals & Drawers
  const [activeTab, setActiveTab] = React.useState("categories")
  const [isCategoryOpen, setIsCategoryOpen] = React.useState(false)
  const [isEditCategory, setIsEditCategory] = React.useState(false)
  const [selectedCategory, setSelectedCategory] = React.useState<FeeCategory | null>(null)
  
  const [isPlanOpen, setIsPlanOpen] = React.useState(false)
  const [isAssignOpen, setIsAssignOpen] = React.useState(false)

  // Category Form
  const [catName, setCatName] = React.useState("")
  const [catDesc, setCatDesc] = React.useState("")

  // Plan Form
  const [planName, setPlanName] = React.useState("")
  const [planDesc, setPlanDesc] = React.useState("")
  const [planAmount, setPlanAmount] = React.useState("")
  const [planYearId, setPlanYearId] = React.useState("AY-2026")

  // Assignment Form
  const [assignStudentId, setAssignStudentId] = React.useState("")
  const [assignPlanId, setAssignPlanId] = React.useState("")

  const [isSubmitting, setIsSubmitting] = React.useState(false)
  const [toast, setToast] = React.useState<{ message: string; type: "success" | "error" | "info" | "warning" } | null>(null)

  const pageSize = 10

  const showToast = (message: string, type: "success" | "error" | "info" | "warning" = "info") => {
    setToast({ message, type })
    setTimeout(() => setToast(null), 4000)
  }

  // Fetch Categories
  const fetchCategories = React.useCallback(async () => {
    setIsLoading(true)
    const skip = (currentPage - 1) * pageSize
    let url = `/api/v1/finance/feecategorys/search?skip=${skip}&limit=${pageSize}`
    if (searchQuery) url += `&q=${encodeURIComponent(searchQuery)}`

    const res = await enterpriseFetch<CategorySearchResponse>(url)
    if (res.success && res.data) {
      setCategories(res.data.items)
      setTotalCount(res.data.total)
    } else {
      showToast(res.message || "Failed to load fee categories", "error")
    }
    setIsLoading(false)
  }, [currentPage, searchQuery])

  // Fetch Fee Plans
  const fetchFeePlans = React.useCallback(async () => {
    setIsPlansLoading(true)
    const res = await enterpriseFetch<FeePlan[]>("/api/v1/finance/feeplans")
    if (res.success && res.data) {
      setFeePlans(res.data)
    } else {
      showToast(res.message || "Failed to load fee plans", "error")
    }
    setIsPlansLoading(false)
  }, [])

  React.useEffect(() => {
    if (activeTab === "categories") {
      fetchCategories()
    } else {
      fetchFeePlans()
    }
  }, [activeTab, fetchCategories, fetchFeePlans])

  // Create/Edit Category
  const handleSaveCategory = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!catName) {
      showToast("Category Name is required", "warning")
      return
    }
    setIsSubmitting(true)
    const body = { name: catName, description: catDesc }

    let res
    if (isEditCategory && selectedCategory) {
      res = await enterpriseFetch<FeeCategory>(`/api/v1/finance/feecategorys/${selectedCategory.id}`, {
        method: "PATCH",
        body: JSON.stringify(body)
      })
    } else {
      res = await enterpriseFetch<FeeCategory>("/api/v1/finance/feecategorys", {
        method: "POST",
        body: JSON.stringify(body)
      })
    }

    if (res.success && res.data) {
      showToast(isEditCategory ? "Category updated" : "Category created successfully", "success")
      setIsCategoryOpen(false)
      setCatName("")
      setCatDesc("")
      fetchCategories()
    } else {
      showToast(res.message || "Failed to save fee category", "error")
    }
    setIsSubmitting(false)
  }

  const handleOpenEditCategory = (cat: FeeCategory) => {
    setSelectedCategory(cat)
    setCatName(cat.name)
    setCatDesc(cat.description || "")
    setIsEditCategory(true)
    setIsCategoryOpen(true)
  }

  const handleDeleteCategory = async (id: string) => {
    if (!confirm("Are you sure you want to delete this category?")) return
    setIsLoading(true)
    const res = await enterpriseFetch(`/api/v1/finance/feecategorys/${id}`, {
      method: "DELETE"
    })
    if (res.success) {
      showToast("Category deleted successfully", "success")
      fetchCategories()
    } else {
      showToast(res.message || "Failed to delete category", "error")
    }
    setIsLoading(false)
  }

  // Create Fee Plan
  const handleCreatePlan = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!planName || !planAmount) {
      showToast("Name and Total Amount are required", "warning")
      return
    }
    setIsSubmitting(true)
    const res = await enterpriseFetch<FeePlan>("/api/v1/finance/feeplans", {
      method: "POST",
      body: JSON.stringify({
        name: planName,
        description: planDesc || undefined,
        total_amount: parseFloat(planAmount),
        academic_year_id: planYearId
      })
    })

    if (res.success && res.data) {
      showToast("Fee Plan created successfully", "success")
      setIsPlanOpen(false)
      setPlanName("")
      setPlanDesc("")
      setPlanAmount("")
      fetchFeePlans()
    } else {
      showToast(res.message || "Failed to create fee plan", "error")
    }
    setIsSubmitting(false)
  }

  // Assign Fee Plan
  const handleAssignPlan = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!assignStudentId || !assignPlanId) {
      showToast("Please provide both Student ID and Fee Plan ID", "warning")
      return
    }
    setIsSubmitting(true)
    const res = await enterpriseFetch("/api/v1/finance/feeplans/assign", {
      method: "POST",
      body: JSON.stringify({
        student_id: assignStudentId,
        fee_plan_id: assignPlanId
      })
    })

    if (res.success) {
      showToast("Fee Plan assigned successfully to student", "success")
      setIsAssignOpen(false)
      setAssignStudentId("")
      setAssignPlanId("")
    } else {
      showToast(res.message || "Failed to assign fee plan", "error")
    }
    setIsSubmitting(false)
  }

  const categoryColumns = [
    { header: "Name", accessor: (item: FeeCategory) => <span className="font-semibold text-slate-900 dark:text-slate-100">{item.name}</span> },
    { header: "Description", accessor: (item: FeeCategory) => <span className="text-slate-500 dark:text-slate-400">{item.description || "-"}</span> },
    { header: "Created", accessor: (item: FeeCategory) => <span className="text-xs text-slate-400">{item.created_at ? new Date(item.created_at).toLocaleDateString() : "-"}</span> },
    {
      header: "Actions",
      accessor: (item: FeeCategory) => (
        <div className="flex gap-2">
          <Button size="sm" variant="outline" onClick={() => handleOpenEditCategory(item)}>
            <Edit className="h-3.5 w-3.5" />
          </Button>
          <Button size="sm" variant="secondary" className="text-red-500 hover:text-red-650" onClick={() => handleDeleteCategory(item.id)}>
            <Trash2 className="h-3.5 w-3.5" />
          </Button>
        </div>
      )
    }
  ]

  return (
    <PageContainer>
      <PageHeader
        title="Fees & Finance Management"
        description="Configure structured school fees, create schedules, and assign plans to active students."
        actions={
          <div className="flex gap-2">
            <Button size="sm" onClick={() => setIsPlanOpen(true)} className="bg-indigo-600 hover:bg-indigo-700 text-white shadow-xs">
              <PlusCircle className="mr-2 h-4 w-4" />
              New Fee Plan
            </Button>
            <Button size="sm" variant="outline" onClick={() => setIsAssignOpen(true)}>
              Assign Plan to Student
            </Button>
          </div>
        }
      />

      <Tabs value={activeTab} onValueChange={setActiveTab}>
        <TabsList className="w-full flex justify-start border-b dark:border-slate-800 mb-6 rounded-none bg-transparent p-0 h-auto">
          <TabsTrigger value="categories" className="rounded-none border-b-2 border-transparent px-6 py-2 text-sm font-medium text-slate-500 hover:text-slate-700 data-[state=active]:border-indigo-600 data-[state=active]:text-indigo-600 dark:text-slate-400 dark:hover:text-slate-200 dark:data-[state=active]:text-indigo-400 bg-transparent shadow-none">
            Fee Categories
          </TabsTrigger>
          <TabsTrigger value="plans" className="rounded-none border-b-2 border-transparent px-6 py-2 text-sm font-medium text-slate-500 hover:text-slate-700 data-[state=active]:border-indigo-600 data-[state=active]:text-indigo-600 dark:text-slate-400 dark:hover:text-slate-200 dark:data-[state=active]:text-indigo-400 bg-transparent shadow-none">
            Fee Plans
          </TabsTrigger>
        </TabsList>

        <TabsContent value="categories" className="space-y-4">
          <div className="flex items-center justify-between gap-4 bg-white dark:bg-slate-900 p-4 rounded-lg border border-slate-200 dark:border-slate-800">
            <SearchBar onSearch={(q) => { setSearchQuery(q); setCurrentPage(1); }} placeholder="Search category names..." />
            <Button size="sm" onClick={() => { setIsEditCategory(false); setIsCategoryOpen(true); }} className="bg-indigo-600 hover:bg-indigo-700 text-white">
              <Plus className="mr-2 h-4 w-4" /> Create Category
            </Button>
          </div>

          <DataTable
            columns={categoryColumns}
            data={categories}
            pageSize={pageSize}
            currentPage={currentPage}
            onPageChange={setCurrentPage}
            totalCount={totalCount}
            isLoading={isLoading}
          />
        </TabsContent>

        <TabsContent value="plans" className="space-y-6">
          {isPlansLoading ? (
            <div className="flex h-32 justify-center items-center">
              <Spinner size="md" className="mr-2" />
              <span>Loading fee plans...</span>
            </div>
          ) : (
            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
              {feePlans.length > 0 ? (
                feePlans.map((plan) => (
                  <Card key={plan.id} className="bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800 relative hover:shadow-md transition-shadow">
                    <CardContent className="p-5 flex flex-col justify-between h-48">
                      <div>
                        <div className="flex justify-between items-start">
                          <h4 className="font-bold text-slate-900 dark:text-slate-100 text-lg leading-tight">{plan.name}</h4>
                          <Badge variant="success">Active</Badge>
                        </div>
                        <p className="text-sm text-slate-400 mt-2 line-clamp-2">{plan.description || "No description provided."}</p>
                      </div>
                      <div className="flex justify-between items-center border-t border-slate-100 dark:border-slate-800 pt-3 mt-3">
                        <div className="flex flex-col">
                          <span className="text-[10px] text-slate-500 uppercase tracking-wider font-bold">Total Amount</span>
                          <span className="text-xl font-bold text-slate-900 dark:text-slate-50 flex items-center">
                            <DollarSign className="h-4 w-4 text-indigo-500" />
                            {plan.total_amount.toLocaleString()}
                          </span>
                        </div>
                        <Button 
                          size="sm" 
                          variant="outline" 
                          onClick={() => {
                            setAssignPlanId(plan.id)
                            setIsAssignOpen(true)
                          }}
                          className="text-xs"
                        >
                          Assign <ArrowRight className="ml-1 h-3 w-3" />
                        </Button>
                      </div>
                    </CardContent>
                  </Card>
                ))
              ) : (
                <div className="col-span-full border border-dashed rounded-lg p-8 text-center text-slate-400">
                  <Receipt className="h-10 w-10 mx-auto text-slate-300 mb-2" />
                  <span>No fee plans configured yet</span>
                </div>
              )}
            </div>
          )}
        </TabsContent>
      </Tabs>

      {/* Create / Edit Category Drawer */}
      <Drawer isOpen={isCategoryOpen} onClose={() => setIsCategoryOpen(false)} side="right" className="w-96 flex flex-col h-full justify-between">
        <div>
          <div className="flex items-center justify-between border-b pb-4 mb-4 dark:border-slate-800">
            <h3 className="text-lg font-semibold text-slate-900 dark:text-slate-100">
              {isEditCategory ? "Edit Category" : "Create Fee Category"}
            </h3>
            <button onClick={() => setIsCategoryOpen(false)} className="text-slate-400 hover:text-slate-600 dark:hover:text-slate-200">
              <X className="h-5 w-5" />
            </button>
          </div>
          <form onSubmit={handleSaveCategory} className="space-y-4">
            <div>
              <label className="text-xs font-semibold text-slate-500 mb-1 block">Category Name</label>
              <Input value={catName} onChange={(e) => setCatName(e.target.value)} placeholder="e.g. Tuition Fee" required />
            </div>
            <div>
              <label className="text-xs font-semibold text-slate-500 mb-1 block">Description</label>
              <Input value={catDesc} onChange={(e) => setCatDesc(e.target.value)} placeholder="Provide context..." />
            </div>
            <div className="pt-4 flex gap-2">
              <Button type="submit" className="flex-1 bg-indigo-600 hover:bg-indigo-700 text-white" disabled={isSubmitting}>
                {isSubmitting ? <Spinner size="sm" /> : "Save Category"}
              </Button>
              <Button type="button" variant="outline" onClick={() => setIsCategoryOpen(false)}>Cancel</Button>
            </div>
          </form>
        </div>
      </Drawer>

      {/* Create Fee Plan Drawer */}
      <Drawer isOpen={isPlanOpen} onClose={() => setIsPlanOpen(false)} side="right" className="w-96 flex flex-col h-full justify-between">
        <div>
          <div className="flex items-center justify-between border-b pb-4 mb-4 dark:border-slate-800">
            <h3 className="text-lg font-semibold text-slate-900 dark:text-slate-100">Configure New Fee Plan</h3>
            <button onClick={() => setIsPlanOpen(false)} className="text-slate-400 hover:text-slate-600 dark:hover:text-slate-200">
              <X className="h-5 w-5" />
            </button>
          </div>
          <form onSubmit={handleCreatePlan} className="space-y-4">
            <div>
              <label className="text-xs font-semibold text-slate-500 mb-1 block">Plan Name</label>
              <Input value={planName} onChange={(e) => setPlanName(e.target.value)} placeholder="e.g. Standard Grade 10 Tuition Plan" required />
            </div>
            <div>
              <label className="text-xs font-semibold text-slate-500 mb-1 block">Description</label>
              <Input value={planDesc} onChange={(e) => setPlanDesc(e.target.value)} placeholder="What is covered in this fee plan..." />
            </div>
            <div>
              <label className="text-xs font-semibold text-slate-500 mb-1 block">Total Amount ($)</label>
              <Input type="number" step="0.01" value={planAmount} onChange={(e) => setPlanAmount(e.target.value)} placeholder="e.g. 1500.00" required />
            </div>
            <div>
              <label className="text-xs font-semibold text-slate-500 mb-1 block">Academic Year ID</label>
              <Input value={planYearId} onChange={(e) => setPlanYearId(e.target.value)} placeholder="e.g. AY-2026" required />
            </div>
            <div className="pt-4 flex gap-2">
              <Button type="submit" className="flex-1 bg-indigo-600 hover:bg-indigo-700 text-white" disabled={isSubmitting}>
                {isSubmitting ? <Spinner size="sm" /> : "Create Plan"}
              </Button>
              <Button type="button" variant="outline" onClick={() => setIsPlanOpen(false)}>Cancel</Button>
            </div>
          </form>
        </div>
      </Drawer>

      {/* Assign Plan Drawer */}
      <Drawer isOpen={isAssignOpen} onClose={() => setIsAssignOpen(false)} side="right" className="w-96 flex flex-col h-full justify-between">
        <div>
          <div className="flex items-center justify-between border-b pb-4 mb-4 dark:border-slate-800">
            <h3 className="text-lg font-semibold text-slate-900 dark:text-slate-100">Assign Fee Plan to Student</h3>
            <button onClick={() => setIsAssignOpen(false)} className="text-slate-400 hover:text-slate-600 dark:hover:text-slate-200">
              <X className="h-5 w-5" />
            </button>
          </div>
          <form onSubmit={handleAssignPlan} className="space-y-4">
            <div>
              <label className="text-xs font-semibold text-slate-500 mb-1 block">Fee Plan ID</label>
              <Input value={assignPlanId} onChange={(e) => setAssignPlanId(e.target.value)} placeholder="The Plan ID reference" required />
            </div>
            <div>
              <label className="text-xs font-semibold text-slate-500 mb-1 block">Student ID</label>
              <Input value={assignStudentId} onChange={(e) => setAssignStudentId(e.target.value)} placeholder="Student UUID to map plan to" required />
            </div>
            <div className="pt-4 flex gap-2">
              <Button type="submit" className="flex-1 bg-indigo-600 hover:bg-indigo-700 text-white" disabled={isSubmitting}>
                {isSubmitting ? <Spinner size="sm" /> : "Confirm Assignment"}
              </Button>
              <Button type="button" variant="outline" onClick={() => setIsAssignOpen(false)}>Cancel</Button>
            </div>
          </form>
        </div>
      </Drawer>

      {/* Toast Alert */}
      {toast && (
        <div className="fixed bottom-4 right-4 z-50">
          <Toast message={toast.message} type={toast.type} onClose={() => setToast(null)} />
        </div>
      )}
    </PageContainer>
  )
}
