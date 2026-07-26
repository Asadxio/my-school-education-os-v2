"use client"

import * as React from "react"
import {
  PageContainer,
  PageHeader,
  SearchBar,
  FilterPanel,
  DataTable,
  Button,
  Badge,
} from "../../../components/ui"
import { PlusCircle, Trash2, Edit } from "lucide-react"

interface Teacher {
  id: string
  name: string
  email: string
  department: string
  status: string
  joinDate: string
}

const MOCK_TEACHERS: Teacher[] = [
  { id: "TCH-001", name: "Albert Einstein", email: "physics.einstein@example.com", department: "Science", status: "Active", joinDate: "2024-09-01" },
  { id: "TCH-002", name: "Marie Curie", email: "chemistry.curie@example.com", department: "Science", status: "Active", joinDate: "2024-09-01" },
  { id: "TCH-003", name: "William Shakespeare", email: "english.shakes@example.com", department: "Humanities", status: "On Leave", joinDate: "2025-01-15" },
]

export default function TeacherPage() {
  const [data, setData] = React.useState<Teacher[]>(MOCK_TEACHERS)
  const [searchQuery, setSearchQuery] = React.useState("")
  const [deptFilter, setDeptFilter] = React.useState("")
  const [currentPage, setCurrentPage] = React.useState(1)
  const [isLoading, setIsLoading] = React.useState(false)

  const handleFilterChange = (name: string, value: string) => {
    if (name === "department") {
      setDeptFilter(value)
      setCurrentPage(1)
    }
  }

  const filteredData = data.filter((item) => {
    const matchesSearch = item.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
                          item.email.toLowerCase().includes(searchQuery.toLowerCase())
    const matchesDept = deptFilter ? item.department === deptFilter : true
    return matchesSearch && matchesDept
  })

  const columns = [
    { header: "ID", accessor: (item: Teacher) => <span className="font-semibold">{item.id}</span> },
    { header: "Name", accessor: (item: Teacher) => <span>{item.name}</span> },
    { header: "Email", accessor: (item: Teacher) => <span>{item.email}</span> },
    { header: "Department", accessor: (item: Teacher) => <span>{item.department}</span> },
    {
      header: "Status",
      accessor: (item: Teacher) => {
        const variants: Record<string, "success" | "warning"> = {
          Active: "success",
          "On Leave": "warning",
        }
        return <Badge variant={variants[item.status] || "secondary"}>{item.status}</Badge>
      },
    },
    { header: "Join Date", accessor: (item: Teacher) => <span>{item.joinDate}</span> },
    {
      header: "Actions",
      accessor: (item: Teacher) => (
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
        title="Teacher Directory"
        description="View academic faculty profiles, department assignments, and status details"
        actions={
          <Button size="sm" className="bg-indigo-600 text-white hover:bg-indigo-700">
            <PlusCircle className="mr-2 h-4 w-4" />
            Add Faculty Member
          </Button>
        }
      />

      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 bg-white dark:bg-slate-900 p-4 rounded-lg border border-slate-200 dark:border-slate-800">
        <SearchBar onSearch={setSearchQuery} placeholder="Search by name or email..." />
        <FilterPanel
          fields={[
            {
              name: "department",
              label: "Department",
              options: [
                { label: "Science", value: "Science" },
                { label: "Humanities", value: "Humanities" },
              ],
            },
          ]}
          selectedFilters={{ department: deptFilter }}
          onFilterChange={handleFilterChange}
        />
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
