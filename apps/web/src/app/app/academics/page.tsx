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
  BookOpen, 
  Layers, 
  Calendar, 
  UserCheck, 
  PlusCircle, 
  X, 
  Edit, 
  Trash2,
  GraduationCap
} from "lucide-react"
import { enterpriseFetch } from "../../../lib/api-client"

interface AcademicYear {
  id: string
  name: string
  start_date: string
  end_date: string
  is_current: boolean
}

interface Campus {
  id: string
  name: string
  code: string
}

interface AcademicClass {
  id: string
  name: string
  code: string
  campus_id: string
}

interface Subject {
  id: string
  name: string
  code: string
  subject_type: string
}

export default function AcademicsPage() {
  const [activeTab, setActiveTab] = React.useState("years")
  const [loading, setLoading] = React.useState(true)
  const [academicYears, setAcademicYears] = React.useState<AcademicYear[]>([])
  const [campuses, setCampuses] = React.useState<Campus[]>([])
  const [classes, setClasses] = React.useState<AcademicClass[]>([])
  const [subjects, setSubjects] = React.useState<Subject[]>([])
  
  const [toastMessage, setToastMessage] = React.useState<string | null>(null)
  const [toastType, setToastType] = React.useState<"success" | "error">("success")

  const [drawerOpen, setDrawerOpen] = React.useState(false)
  const [drawerType, setDrawerType] = React.useState<"year" | "campus" | "class" | "subject">("year")
  const [formData, setFormData] = React.useState<any>({})

  const loadData = React.useCallback(async () => {
    setLoading(true)
    try:
      const [yearsRes, campusesRes, classesRes, subjectsRes] = await Promise.all([
        enterpriseFetch("/api/v1/academics/academicyears").catch(() => []),
        enterpriseFetch("/api/v1/academics/campuses").catch(() => []),
        enterpriseFetch("/api/v1/academics/classes").catch(() => []),
        enterpriseFetch("/api/v1/academics/subjects").catch(() => [])
      ])
      setAcademicYears(Array.isArray(yearsRes) ? yearsRes : [])
      setCampuses(Array.isArray(campusesRes) ? campusesRes : [])
      setClasses(Array.isArray(classesRes) ? classesRes : [])
      setSubjects(Array.isArray(subjectsRes) ? subjectsRes : [])
    } catch (err: any) {
      setToastMessage("Failed to load academics metadata: " + err.message)
      setToastType("error")
    } finally {
      setLoading(false)
    }
  }, [])

  React.useEffect(() => {
    loadData()
  }, [loadData])

  const handleCreateSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      let endpoint = ""
      if (drawerType === "year") endpoint = "/api/v1/academics/academicyears"
      else if (drawerType === "campus") endpoint = "/api/v1/academics/campuses"
      else if (drawerType === "class") endpoint = "/api/v1/academics/classes"
      else if (drawerType === "subject") endpoint = "/api/v1/academics/subjects"

      await enterpriseFetch(endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(formData)
      })

      setToastMessage(`${drawerType.toUpperCase()} created successfully`)
      setToastType("success")
      setDrawerOpen(false)
      setFormData({})
      loadData()
    } catch (err: any) {
      setToastMessage(err.message || "Operation failed")
      setToastType("error")
    }
  }

  return (
    <PageContainer>
      <PageHeader 
        title="Academics Management" 
        subtitle="Manage academic years, campuses, classes, subjects, and teacher assignments."
      >
        <Button onClick={() => { setDrawerType("year"); setDrawerOpen(true); }}>
          <PlusCircle className="mr-2 h-4 w-4" /> Add Academic Year
        </Button>
        <Button variant="outline" onClick={() => { setDrawerType("subject"); setDrawerOpen(true); }}>
          <PlusCircle className="mr-2 h-4 w-4" /> Add Subject
        </Button>
      </PageHeader>

      {toastMessage && (
        <Toast 
          type={toastType} 
          message={toastMessage} 
          onClose={() => setToastMessage(null)} 
        />
      )}

      {loading ? (
        <div className="flex justify-center p-12">
          <Spinner size="lg" />
        </div>
      ) : (
        <Tabs value={activeTab} onValueChange={setActiveTab}>
          <TabsList className="mb-6">
            <TabsTrigger value="years">
              <Calendar className="mr-2 h-4 w-4" /> Academic Years ({academicYears.length})
            </TabsTrigger>
            <TabsTrigger value="campuses">
              <Layers className="mr-2 h-4 w-4" /> Campuses ({campuses.length})
            </TabsTrigger>
            <TabsTrigger value="classes">
              <GraduationCap className="mr-2 h-4 w-4" /> Classes ({classes.length})
            </TabsTrigger>
            <TabsTrigger value="subjects">
              <BookOpen className="mr-2 h-4 w-4" /> Subjects ({subjects.length})
            </TabsTrigger>
          </TabsList>

          <TabsContent value="years">
            <Card>
              <CardContent className="p-6">
                <DataTable 
                  columns={[
                    { header: "Name", accessorKey: "name" },
                    { header: "Start Date", accessorKey: "start_date" },
                    { header: "End Date", accessorKey: "end_date" },
                    { 
                      header: "Status", 
                      cell: (row: AcademicYear) => (
                        <Badge variant={row.is_current ? "success" : "secondary"}>
                          {row.is_current ? "Active Year" : "Inactive"}
                        </Badge>
                      ) 
                    }
                  ]}
                  data={academicYears}
                />
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="campuses">
            <Card>
              <CardContent className="p-6">
                <DataTable 
                  columns={[
                    { header: "Campus Name", accessorKey: "name" },
                    { header: "Campus Code", accessorKey: "code" }
                  ]}
                  data={campuses}
                />
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="classes">
            <Card>
              <CardContent className="p-6">
                <DataTable 
                  columns={[
                    { header: "Class Name", accessorKey: "name" },
                    { header: "Code", accessorKey: "code" },
                    { header: "Campus ID", accessorKey: "campus_id" }
                  ]}
                  data={classes}
                />
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="subjects">
            <Card>
              <CardContent className="p-6">
                <DataTable 
                  columns={[
                    { header: "Subject Name", accessorKey: "name" },
                    { header: "Code", accessorKey: "code" },
                    { header: "Type", accessorKey: "subject_type" }
                  ]}
                  data={subjects}
                />
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      )}

      <Drawer open={drawerOpen} onClose={() => setDrawerOpen(false)} title={`Create ${drawerType.toUpperCase()}`}>
        <form onSubmit={handleCreateSubmit} className="space-y-4 p-4">
          <div>
            <label className="block text-sm font-medium mb-1">Name</label>
            <Input 
              required
              value={formData.name || ""} 
              onChange={(e) => setFormData({ ...formData, name: e.target.value })} 
              placeholder="e.g. 2026-2027 or Mathematics"
            />
          </div>
          {drawerType === "year" && (
            <>
              <div>
                <label className="block text-sm font-medium mb-1">Start Date</label>
                <Input 
                  type="date"
                  required
                  value={formData.start_date || ""} 
                  onChange={(e) => setFormData({ ...formData, start_date: e.target.value })} 
                />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1">End Date</label>
                <Input 
                  type="date"
                  required
                  value={formData.end_date || ""} 
                  onChange={(e) => setFormData({ ...formData, end_date: e.target.value })} 
                />
              </div>
            </>
          )}
          {drawerType === "subject" && (
            <div>
              <label className="block text-sm font-medium mb-1">Subject Code</label>
              <Input 
                required
                value={formData.code || ""} 
                onChange={(e) => setFormData({ ...formData, code: e.target.value })} 
                placeholder="e.g. MATH101"
              />
            </div>
          )}
          <div className="flex justify-end gap-2 pt-4">
            <Button variant="outline" type="button" onClick={() => setDrawerOpen(false)}>
              Cancel
            </Button>
            <Button type="submit">Create</Button>
          </div>
        </form>
      </Drawer>
    </PageContainer>
  )
}
