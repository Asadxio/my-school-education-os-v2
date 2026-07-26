"use client"

import * as React from "react"
import {
  PageContainer,
  PageHeader,
  SearchBar,
  DataTable,
  Button,
  Badge,
} from "../../../components/ui"
import { PlusCircle, Trash2, Edit } from "lucide-react"

interface Branch {
  id: string
  name: string
  location: string
  principal: string
  revenue: string
  status: string
}

const MOCK_BRANCHES: Branch[] = [
  { id: "BRN-001", name: "Main Campus (Downtown)", location: "New York, NY", principal: "Dr. Angela Martin", revenue: "$580,000", status: "Active" },
  { id: "BRN-002", name: "Westside Elementary Branch", location: "Los Angeles, CA", principal: "Mr. Arthur Pendelton", revenue: "$320,000", status: "Active" },
  { id: "BRN-003", name: "Eastside Tech Campus", location: "Seattle, WA", principal: "Mrs. Susan Vance", revenue: "$140,000", status: "Active" },
]

export default function SchoolownerPage() {
  const [data, setData] = React.useState<Branch[]>(MOCK_BRANCHES)
  const [searchQuery, setSearchQuery] = React.useState("")
  const [currentPage, setCurrentPage] = React.useState(1)
  const [isLoading, setIsLoading] = React.useState(false)

  const filteredData = data.filter((item) => {
    return item.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
           item.location.toLowerCase().includes(searchQuery.toLowerCase())
  })

  const columns = [
    { header: "Branch ID", accessor: (item: Branch) => <span className="font-semibold">{item.id}</span> },
    { header: "Campus Name", accessor: (item: Branch) => <span className="font-bold">{item.name}</span> },
    { header: "Location", accessor: (item: Branch) => <span>{item.location}</span> },
    { header: "Campus Principal", accessor: (item: Branch) => <span>{item.principal}</span> },
    { header: "Annual Revenue", accessor: (item: Branch) => <span className="text-emerald-600 dark:text-emerald-400 font-bold">{item.revenue}</span> },
    {
      header: "Status",
      accessor: (item: Branch) => (
        <Badge variant={item.status === "Active" ? "success" : "secondary"}>{item.status}</Badge>
      ),
    },
    {
      header: "Actions",
      accessor: (item: Branch) => (
        <div className="flex gap-2">
          <Button size="sm" variant="outline"><Edit className="h-3.5 w-3.5" /></Button>
          <Button size="sm" variant="secondary" className="text-red-500 hover:text-red-600"><Trash2 className="h-3.5 w-3.5" /></Button>
        </div>
      ),
    },
  ]

  return (
    <PageContainer>
      <PageHeader
        title="School Owner - Executive Dashboard"
        description="Monitor multi-branch campus operations, annual collections, and administrative appointments"
        actions={
          <Button size="sm" className="bg-indigo-600 text-white hover:bg-indigo-700">
            <PlusCircle className="mr-2 h-4 w-4" />
            Add New Campus Branch
          </Button>
        }
      />

      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 bg-white dark:bg-slate-900 p-4 rounded-lg border border-slate-200 dark:border-slate-800">
        <SearchBar onSearch={setSearchQuery} placeholder="Search campus location or name..." />
      </div>

      <DataTable
        columns={columns}
        data={filteredData}
        pageSize={5}
        currentPage={currentPage}
        onPageChange={setCurrentPage}
        totalCount={filteredData.length}
        isLoading={isLoading}
      />
    </PageContainer>
  )
}
