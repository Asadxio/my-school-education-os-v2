"use client"

import * as React from "react"
import {
  PageContainer,
  PageHeader,
  SearchBar,
  DataTable,
  Button,
} from "../../../components/ui"
import { PlusCircle, Trash2, Edit } from "lucide-react"

interface Parent {
  id: string
  name: string
  email: string
  phone: string
  linkedStudents: string
}

const MOCK_PARENTS: Parent[] = [
  { id: "PRT-001", name: "Mark Doe", email: "mark.doe@example.com", phone: "+1-555-0190", linkedStudents: "John Doe (Grade 10)" },
  { id: "PRT-002", name: "Robert Smith", email: "robert.s@example.com", phone: "+1-555-0192", linkedStudents: "Jane Smith (Grade 10)" },
  { id: "PRT-003", name: "Mary Johnson", email: "mary.j@example.com", phone: "+1-555-0195", linkedStudents: "Michael Johnson (Grade 11)" },
]

export default function ParentPage() {
  const [data, setData] = React.useState<Parent[]>(MOCK_PARENTS)
  const [searchQuery, setSearchQuery] = React.useState("")
  const [currentPage, setCurrentPage] = React.useState(1)
  const [isLoading, setIsLoading] = React.useState(false)

  const filteredData = data.filter((item) => {
    return item.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
           item.email.toLowerCase().includes(searchQuery.toLowerCase())
  })

  const columns = [
    { header: "ID", accessor: (item: Parent) => <span className="font-semibold">{item.id}</span> },
    { header: "Name", accessor: (item: Parent) => <span>{item.name}</span> },
    { header: "Email", accessor: (item: Parent) => <span>{item.email}</span> },
    { header: "Phone Number", accessor: (item: Parent) => <span>{item.phone}</span> },
    { header: "Linked Students", accessor: (item: Parent) => <span>{item.linkedStudents}</span> },
    {
      header: "Actions",
      accessor: (item: Parent) => (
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
        title="Parents & Guardians"
        description="Manage parent directory records and link parents with student profiles"
        actions={
          <Button size="sm" className="bg-indigo-600 text-white hover:bg-indigo-700">
            <PlusCircle className="mr-2 h-4 w-4" />
            Add Parent Record
          </Button>
        }
      />

      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 bg-white dark:bg-slate-900 p-4 rounded-lg border border-slate-200 dark:border-slate-800">
        <SearchBar onSearch={setSearchQuery} placeholder="Search by name or email..." />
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
