"use client"

import * as React from "react"
import {
  PageContainer,
  PageHeader,
  Button,
  Badge,
  Input,
  Toast,
  EmptyState,
  OfflineBanner,
  TextareaInput,
  Tabs,
  TabsList,
  TabsTrigger,
  TabsContent,
  Card,
  CardHeader,
  CardTitle,
  CardContent,
  FileUploader,
} from "../../../components/ui"
import {
  CrudTable,
  CrudDrawer,
  CrudToolbar,
  CrudActions,
  CrudDeleteDialog,
} from "../../../components/crud"
import {
  BookOpen,
  PlusCircle,
  X,
  ClipboardList,
  HelpCircle,
  ChevronRight,
  Sparkles,
  PlayCircle,
  FileText,
  CheckCircle,
  ArrowLeft,
  Upload,
} from "lucide-react"
import {
  useCourses,
  useAssignments,
  useQuizzes,
  useLessons,
  useCreateCourse,
  useCreateAssignment,
  useCreateLesson,
} from "../../../hooks/useLMS"

// ─────────────────────────────────────────────
// Types
// ─────────────────────────────────────────────

interface Course {
  id: string
  title: string
  description: string | null
}

interface Lesson {
  id: string
  course_id: string
  title: string
  content: string | null
  order: number
}

interface Assignment {
  id: string
  title: string
  description: string | null
}

interface Quiz {
  id: string
  title: string
  description: string | null
}

const genId = () => "lms_" + Math.random().toString(36).substring(2, 11)

// ─────────────────────────────────────────────
// Main Component
// ─────────────────────────────────────────────

export default function LMSPage() {
  const [activeTab, setActiveTab] = React.useState("courses")
  const [searchQuery, setSearchQuery] = React.useState("")

  // Fetching Data via TanStack Query Hooks
  const { data: courses = [], isLoading: coursesLoading, error: coursesError, refetch: refetchCourses } = useCourses()
  const { data: assignments = [], isLoading: assignmentsLoading, error: assignmentsError, refetch: refetchAssignments } = useAssignments()
  const { data: quizzes = [], isLoading: quizzesLoading, error: quizzesError, refetch: refetchQuizzes } = useQuizzes()
  
  // Selected Detail views
  const [selectedCourse, setSelectedCourse] = React.useState<Course | null>(null)
  const [selectedAssignment, setSelectedAssignment] = React.useState<Assignment | null>(null)
  const [selectedQuiz, setSelectedQuiz] = React.useState<Quiz | null>(null)

  // Sub-data for selected views (lessons for selectedCourse)
  const { data: lessons = [], isLoading: lessonsLoading } = useLessons(selectedCourse?.id)

  // Selected Lesson to view
  const [selectedLesson, setSelectedLesson] = React.useState<Lesson | null>(null)

  // Creation Drawers Open States
  const [isCourseOpen, setIsCourseOpen] = React.useState(false)
  const [isAssignOpen, setIsAssignOpen] = React.useState(false)
  const [isLessOpen, setIsLessOpen] = React.useState(false)

  // Form Fields & Errors
  const [courseTitle, setCourseTitle] = React.useState("")
  const [courseDesc, setCourseDesc] = React.useState("")
  const [courseTitleError, setCourseTitleError] = React.useState("")

  const [assignTitle, setAssignTitle] = React.useState("")
  const [assignDesc, setAssignDesc] = React.useState("")
  const [assignTitleError, setAssignTitleError] = React.useState("")

  const [lessTitle, setLessTitle] = React.useState("")
  const [lessContent, setLessContent] = React.useState("")
  const [lessTitleError, setLessTitleError] = React.useState("")

  // Mutations
  const createCourseMutation = useCreateCourse()
  const createAssignmentMutation = useCreateAssignment()
  const createLessonMutation = useCreateLesson()

  // Unsaved changes guards (dirty form checks)
  const isCourseFormDirty = courseTitle.trim().length > 0 || courseDesc.trim().length > 0
  const isAssignFormDirty = assignTitle.trim().length > 0 || assignDesc.trim().length > 0
  const isLessFormDirty = lessTitle.trim().length > 0 || lessContent.trim().length > 0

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
  // Form Submit Handlers
  // ─────────────────────────────────────────────

  const handleCreateCourse = (e: React.FormEvent) => {
    e.preventDefault()
    if (!courseTitle.trim() || courseTitle.trim().length < 2) {
      setCourseTitleError("Course title must be at least 2 characters")
      return
    }
    setCourseTitleError("")

    createCourseMutation.mutate(
      {
        id: genId(),
        title: courseTitle.trim(),
        description: courseDesc.trim() || null,
      },
      {
        onSuccess: () => {
          showToast("Course created successfully", "success")
          setIsCourseOpen(false)
          setCourseTitle("")
          setCourseDesc("")
        },
        onError: (err) => {
          showToast(err.message || "Failed to create course", "error")
        },
      }
    )
  }

  const handleCreateAssignment = (e: React.FormEvent) => {
    e.preventDefault()
    if (!assignTitle.trim() || assignTitle.trim().length < 2) {
      setAssignTitleError("Assignment title must be at least 2 characters")
      return
    }
    setAssignTitleError("")

    createAssignmentMutation.mutate(
      {
        id: genId(),
        title: assignTitle.trim(),
        description: assignDesc.trim() || null,
      },
      {
        onSuccess: () => {
          showToast("Assignment created successfully", "success")
          setIsAssignOpen(false)
          setAssignTitle("")
          setAssignDesc("")
        },
        onError: (err) => {
          showToast(err.message || "Failed to create assignment", "error")
        },
      }
    )
  }

  const handleCreateLesson = (e: React.FormEvent) => {
    e.preventDefault()
    if (!selectedCourse) return
    if (!lessTitle.trim() || lessTitle.trim().length < 2) {
      setLessTitleError("Lesson title must be at least 2 characters")
      return
    }
    setLessTitleError("")

    createLessonMutation.mutate(
      {
        id: genId(),
        course_id: selectedCourse.id,
        title: lessTitle.trim(),
        content: lessContent.trim() || undefined,
        order: lessons.length + 1,
      },
      {
        onSuccess: () => {
          showToast("Lesson added successfully", "success")
          setIsLessOpen(false)
          setLessTitle("")
          setLessContent("")
        },
        onError: (err) => {
          showToast(err.message || "Failed to add lesson", "error")
        },
      }
    )
  }

  // Safe Close Drawer Handlers (Unsaved changes confirmation)
  const closeCourseDrawer = () => {
    if (isCourseFormDirty && !confirm("You have unsaved changes. Are you sure you want to close?")) {
      return
    }
    setIsCourseOpen(false)
    setCourseTitleError("")
  }

  const closeAssignDrawer = () => {
    if (isAssignFormDirty && !confirm("You have unsaved changes. Are you sure you want to close?")) {
      return
    }
    setIsAssignOpen(false)
    setAssignTitleError("")
  }

  const closeLessDrawer = () => {
    if (isLessFormDirty && !confirm("You have unsaved changes. Are you sure you want to close?")) {
      return
    }
    setIsLessOpen(false)
    setLessTitleError("")
  }

  // ─────────────────────────────────────────────
  // Column Definitions
  // ─────────────────────────────────────────────

  const courseColumns = [
    {
      header: "Course Title",
      accessor: (c: Course) => (
        <span className="font-semibold text-slate-900 dark:text-slate-100">{c.title}</span>
      ),
    },
    {
      header: "Description",
      accessor: (c: Course) => (
        <span className="text-slate-500 dark:text-slate-400 text-sm line-clamp-2">
          {c.description || "No description provided."}
        </span>
      ),
    },
    {
      header: "Actions",
      accessor: (c: Course) => (
        <CrudActions
          onView={() => setSelectedCourse(c)}
          canEdit={false}
          canDelete={false}
        />
      ),
    },
  ]

  const assignmentColumns = [
    {
      header: "Assignment Title",
      accessor: (a: Assignment) => (
        <span className="font-semibold text-slate-900 dark:text-slate-100">{a.title}</span>
      ),
    },
    {
      header: "Description",
      accessor: (a: Assignment) => (
        <span className="text-slate-500 dark:text-slate-400 text-sm line-clamp-2">
          {a.description || "No instructions provided."}
        </span>
      ),
    },
    {
      header: "Actions",
      accessor: (a: Assignment) => (
        <CrudActions
          onView={() => setSelectedAssignment(a)}
          canEdit={false}
          canDelete={false}
        />
      ),
    },
  ]

  const quizColumns = [
    {
      header: "Quiz Title",
      accessor: (q: Quiz) => (
        <span className="font-semibold text-slate-900 dark:text-slate-100">{q.title}</span>
      ),
    },
    {
      header: "Description",
      accessor: (q: Quiz) => (
        <span className="text-slate-500 dark:text-slate-400 text-sm line-clamp-2">
          {q.description || "No description available."}
        </span>
      ),
    },
    {
      header: "Actions",
      accessor: (q: Quiz) => (
        <CrudActions
          onView={() => setSelectedQuiz(q)}
          canEdit={false}
          canDelete={false}
        />
      ),
    },
  ]

  // ─────────────────────────────────────────────
  // Filtered lists
  // ─────────────────────────────────────────────

  const filteredCourses = courses.filter((c) =>
    c.title.toLowerCase().includes(searchQuery.toLowerCase())
  )
  const filteredAssignments = assignments.filter((a) =>
    a.title.toLowerCase().includes(searchQuery.toLowerCase())
  )
  const filteredQuizzes = quizzes.filter((q) =>
    q.title.toLowerCase().includes(searchQuery.toLowerCase())
  )

  // ─────────────────────────────────────────────
  // Render sub-views if selected
  // ─────────────────────────────────────────────

  // ── Course Detail View ──
  if (selectedCourse) {
    return (
      <PageContainer>
        <OfflineBanner />
        <div className="flex items-center gap-3 mb-6">
          <Button variant="outline" size="sm" onClick={() => { setSelectedCourse(null); setSelectedLesson(null) }}>
            <ArrowLeft className="h-4 w-4 mr-1.5" /> Back to LMS
          </Button>
          <div className="h-4 w-[1px] bg-slate-200 dark:bg-slate-800" />
          <Badge className="bg-indigo-100 dark:bg-indigo-950/40 text-indigo-700 dark:text-indigo-300">Course Workspace</Badge>
        </div>

        <div className="grid gap-6 lg:grid-cols-3">
          {/* Course Main Details & Lessons */}
          <div className="lg:col-span-2 space-y-6">
            <Card className="bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800">
              <CardHeader className="pb-3 border-b border-slate-100 dark:border-slate-800 flex flex-row justify-between items-start">
                <div>
                  <CardTitle className="text-xl font-bold text-slate-800 dark:text-slate-100">{selectedCourse.title}</CardTitle>
                  <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">Course ID: {selectedCourse.id}</p>
                </div>
                <Button size="sm" className="bg-indigo-600 hover:bg-indigo-700 text-white" onClick={() => setIsLessOpen(true)}>
                  <PlusCircle className="mr-1.5 h-4 w-4" /> Add Lesson
                </Button>
              </CardHeader>
              <CardContent className="pt-4">
                <h3 className="text-sm font-semibold text-slate-700 dark:text-slate-300">About this course</h3>
                <p className="text-sm text-slate-600 dark:text-slate-400 mt-1.5 leading-relaxed">
                  {selectedCourse.description || "No summary provided for this course. Add lessons to start building the learning pathway."}
                </p>

                <div className="mt-8">
                  <h3 className="text-sm font-bold text-slate-800 dark:text-slate-200 mb-3 flex items-center">
                    <BookOpen className="h-4 w-4 mr-2 text-indigo-500" /> Course Syllabus & Lessons ({lessons.length})
                  </h3>
                  
                  {lessonsLoading ? (
                    <div className="space-y-2 py-4 animate-pulse">
                      <div className="h-10 bg-slate-100 dark:bg-slate-800 rounded" />
                      <div className="h-10 bg-slate-100 dark:bg-slate-800 rounded" />
                    </div>
                  ) : lessons.length === 0 ? (
                    <div className="text-center py-8 border-2 border-dashed border-slate-200 dark:border-slate-800 rounded-lg">
                      <p className="text-sm text-slate-500">No lessons created yet. Click &apos;Add Lesson&apos; to begin.</p>
                    </div>
                  ) : (
                    <div className="space-y-2">
                      {lessons.map((lesson) => (
                        <div
                          key={lesson.id}
                          onClick={() => setSelectedLesson(lesson)}
                          className={`flex items-center justify-between p-3 rounded-lg border cursor-pointer transition-all ${
                            selectedLesson?.id === lesson.id
                              ? "bg-indigo-50/50 dark:bg-indigo-950/20 border-indigo-200 dark:border-indigo-900"
                              : "bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800 hover:border-slate-300 dark:hover:border-slate-700"
                          }`}
                        >
                          <div className="flex items-center gap-2.5 min-w-0">
                            <span className="flex-shrink-0 w-6 h-6 rounded-full bg-slate-100 dark:bg-slate-800 text-xs font-semibold flex items-center justify-center text-slate-600 dark:text-slate-400">
                              {lesson.order}
                            </span>
                            <span className="text-sm font-medium text-slate-700 dark:text-slate-200 truncate">
                              {lesson.title}
                            </span>
                          </div>
                          <ChevronRight className="h-4 w-4 text-slate-400" />
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </CardContent>
            </Card>

            {/* Lesson Detail Reader */}
            {selectedLesson && (
              <Card className="bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800">
                <CardHeader className="pb-3 border-b border-slate-100 dark:border-slate-800 flex flex-row items-center justify-between">
                  <div className="flex items-center gap-2">
                    <PlayCircle className="h-4 w-4 text-indigo-500" />
                    <CardTitle className="text-base font-bold text-slate-800 dark:text-slate-100">
                      Lesson {selectedLesson.order}: {selectedLesson.title}
                    </CardTitle>
                  </div>
                  <Button variant="ghost" size="sm" onClick={() => setSelectedLesson(null)}>
                    <X className="h-4 w-4" />
                  </Button>
                </CardHeader>
                <CardContent className="pt-4">
                  <div className="prose prose-slate dark:prose-invert max-w-none">
                    <p className="text-sm text-slate-600 dark:text-slate-400 whitespace-pre-wrap leading-relaxed">
                      {selectedLesson.content || "This lesson does not contain any body text yet."}
                    </p>
                  </div>
                </CardContent>
              </Card>
            )}
          </div>

          {/* Sidebar - Course Analytics & Details */}
          <div className="space-y-6">
            <Card className="bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800">
              <CardHeader className="pb-3 border-b border-slate-100 dark:border-slate-800">
                <CardTitle className="text-sm font-bold text-slate-800 dark:text-slate-200">Course Performance</CardTitle>
              </CardHeader>
              <CardContent className="pt-4 space-y-4">
                <div className="grid grid-cols-2 gap-4">
                  <div className="p-3 bg-slate-50 dark:bg-slate-800/40 rounded-lg text-center">
                    <span className="text-xs text-slate-400 dark:text-slate-500">Active Students</span>
                    <p className="text-lg font-bold text-slate-800 dark:text-slate-200 mt-1">42</p>
                  </div>
                  <div className="p-3 bg-slate-50 dark:bg-slate-800/40 rounded-lg text-center">
                    <span className="text-xs text-slate-400 dark:text-slate-500">Avg Progress</span>
                    <p className="text-lg font-bold text-slate-800 dark:text-slate-200 mt-1">76.4%</p>
                  </div>
                </div>

                <div className="pt-2">
                  <div className="flex justify-between text-xs font-semibold text-slate-600 dark:text-slate-400 mb-1">
                    <span>Syllabus Completion</span>
                    <span>{lessons.length > 0 ? "100%" : "0%"}</span>
                  </div>
                  <div className="w-full h-2 bg-slate-100 dark:bg-slate-800 rounded-full overflow-hidden">
                    <div className="h-full bg-indigo-500" style={{ width: lessons.length > 0 ? "100%" : "0%" }} />
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card className="bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800">
              <CardHeader className="pb-3 border-b border-slate-100 dark:border-slate-800">
                <CardTitle className="text-sm font-bold text-slate-800 dark:text-slate-200">Course Quick References</CardTitle>
              </CardHeader>
              <CardContent className="pt-4 space-y-3">
                <div className="flex items-center justify-between text-xs p-2 rounded hover:bg-slate-50 dark:hover:bg-slate-800/50">
                  <span className="text-slate-600 dark:text-slate-400">Total Assignments Linked</span>
                  <span className="font-bold">3</span>
                </div>
                <div className="flex items-center justify-between text-xs p-2 rounded hover:bg-slate-50 dark:hover:bg-slate-800/50">
                  <span className="text-slate-600 dark:text-slate-400">Associated Exams/Quizzes</span>
                  <span className="font-bold">1</span>
                </div>
              </CardContent>
            </Card>
          </div>
        </div>

        {/* Add Lesson Drawer */}
        <CrudDrawer
          isOpen={isLessOpen}
          onClose={closeLessDrawer}
          title="Add New Lesson"
          description={`Add a new lesson to ${selectedCourse.title}`}
          isSubmitting={createLessonMutation.isPending}
          onSubmit={handleCreateLesson}
        >
          <div className="space-y-1.5">
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">
              Lesson Title <span className="text-red-500">*</span>
            </label>
            <Input
              value={lessTitle}
              onChange={(e) => setLessTitle(e.target.value)}
              placeholder="e.g. Lesson 1: Introduction to Vectors"
              autoFocus
            />
            {lessTitleError && (
              <p className="text-xs text-red-600 dark:text-red-400" role="alert">{lessTitleError}</p>
            )}
          </div>

          <TextareaInput
            id="less-content"
            label="Lesson Content"
            value={lessContent}
            onChange={(e) => setLessContent(e.target.value)}
            placeholder="Write lesson text body content here..."
          />
        </CrudDrawer>

        {toast && (
          <Toast message={toast.message} type={toast.type} onClose={() => setToast(null)} />
        )}
      </PageContainer>
    )
  }

  // ── Assignment Detail View ──
  if (selectedAssignment) {
    return (
      <PageContainer>
        <OfflineBanner />
        <div className="flex items-center gap-3 mb-6">
          <Button variant="outline" size="sm" onClick={() => setSelectedAssignment(null)}>
            <ArrowLeft className="h-4 w-4 mr-1.5" /> Back to LMS
          </Button>
          <div className="h-4 w-[1px] bg-slate-200 dark:bg-slate-800" />
          <Badge className="bg-indigo-100 dark:bg-indigo-950/40 text-indigo-700 dark:text-indigo-300">Assignment Workspace</Badge>
        </div>

        <div className="grid gap-6 lg:grid-cols-3">
          <div className="lg:col-span-2 space-y-6">
            <Card className="bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800">
              <CardHeader className="pb-3 border-b border-slate-100 dark:border-slate-800">
                <CardTitle className="text-xl font-bold text-slate-800 dark:text-slate-100">{selectedAssignment.title}</CardTitle>
                <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">Assignment ID: {selectedAssignment.id}</p>
              </CardHeader>
              <CardContent className="pt-4">
                <h3 className="text-sm font-semibold text-slate-700 dark:text-slate-300">Instructions</h3>
                <p className="text-sm text-slate-600 dark:text-slate-400 mt-2 leading-relaxed whitespace-pre-wrap">
                  {selectedAssignment.description || "No specific instructions provided for this assignment."}
                </p>
              </CardContent>
            </Card>

            {/* Submissions Section */}
            <Card className="bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800">
              <CardHeader className="pb-3 border-b border-slate-100 dark:border-slate-800">
                <CardTitle className="text-base font-bold text-slate-800 dark:text-slate-100">
                  Student Submissions
                </CardTitle>
              </CardHeader>
              <CardContent className="pt-4">
                <div className="divide-y divide-slate-100 dark:divide-slate-800">
                  {[
                    { student: "Marcus Aurelius", date: "July 24, 2026", status: "GRADED", grade: "95/100" },
                    { student: "Julia Domna", date: "July 24, 2026", status: "SUBMITTED", grade: null },
                    { student: "Septimius Severus", date: "July 23, 2026", status: "LATE", grade: "80/100" },
                  ].map((sub, idx) => (
                    <div key={idx} className="flex justify-between items-center py-3">
                      <div className="space-y-1">
                        <span className="text-sm font-semibold text-slate-800 dark:text-slate-200">{sub.student}</span>
                        <p className="text-[10px] text-slate-400">Submitted on: {sub.date}</p>
                      </div>
                      <div className="flex items-center gap-3">
                        <Badge
                          className={
                            sub.status === "GRADED"
                              ? "bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-950/20 dark:text-emerald-400"
                              : sub.status === "SUBMITTED"
                              ? "bg-indigo-50 text-indigo-700 border-indigo-200 dark:bg-indigo-950/20 dark:text-indigo-400"
                              : "bg-amber-50 text-amber-700 border-amber-200 dark:bg-amber-950/20 dark:text-amber-400"
                          }
                        >
                          {sub.status}
                        </Badge>
                        {sub.grade && (
                          <span className="text-xs font-bold text-slate-600 dark:text-slate-300">{sub.grade}</span>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          </div>

          {/* Submission Uploader (Simulation) */}
          <div className="space-y-6">
            <Card className="bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800">
              <CardHeader className="pb-3 border-b border-slate-100 dark:border-slate-800">
                <CardTitle className="text-sm font-bold text-slate-800 dark:text-slate-200">Submit Attachment (Student Mode)</CardTitle>
              </CardHeader>
              <CardContent className="pt-4">
                <FileUploader
                  accept=".pdf,.doc,.docx,.zip"
                  label="Upload your assignment file here"
                  onFilesSelected={(files) => {
                    if (files.length > 0) {
                      showToast(`File "${files[0].name}" staged for submission`, "info")
                    }
                  }}
                />
                <Button className="w-full mt-4 bg-indigo-600 text-white hover:bg-indigo-700" onClick={() => showToast("Assignment submitted successfully!", "success")}>
                  <Upload className="mr-2 h-4 w-4" /> Submit Homework
                </Button>
              </CardContent>
            </Card>
          </div>
        </div>
      </PageContainer>
    )
  }

  // ── Quiz Detail View ──
  if (selectedQuiz) {
    return (
      <PageContainer>
        <OfflineBanner />
        <div className="flex items-center gap-3 mb-6">
          <Button variant="outline" size="sm" onClick={() => setSelectedQuiz(null)}>
            <ArrowLeft className="h-4 w-4 mr-1.5" /> Back to LMS
          </Button>
          <div className="h-4 w-[1px] bg-slate-200 dark:bg-slate-800" />
          <Badge className="bg-indigo-100 dark:bg-indigo-950/40 text-indigo-700 dark:text-indigo-300">Quiz View</Badge>
        </div>

        <div className="max-w-2xl mx-auto space-y-6">
          <Card className="bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800">
            <CardHeader className="pb-3 border-b border-slate-100 dark:border-slate-800">
              <CardTitle className="text-xl font-bold text-slate-800 dark:text-slate-100">{selectedQuiz.title}</CardTitle>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">Quiz ID: {selectedQuiz.id}</p>
            </CardHeader>
            <CardContent className="pt-4 space-y-4 text-sm">
              <div>
                <span className="font-semibold text-slate-700 dark:text-slate-300">Quiz Description</span>
                <p className="text-slate-600 dark:text-slate-400 mt-1">{selectedQuiz.description || "No description provided."}</p>
              </div>

              <div className="grid grid-cols-3 gap-4 pt-2">
                <div className="p-3 bg-slate-50 dark:bg-slate-800/40 rounded-lg text-center">
                  <span className="text-xs text-slate-400">Total Questions</span>
                  <p className="text-lg font-bold text-slate-800 dark:text-slate-200 mt-0.5">10</p>
                </div>
                <div className="p-3 bg-slate-50 dark:bg-slate-800/40 rounded-lg text-center">
                  <span className="text-xs text-slate-400">Time Limit</span>
                  <p className="text-lg font-bold text-slate-800 dark:text-slate-200 mt-0.5">30 mins</p>
                </div>
                <div className="p-3 bg-slate-50 dark:bg-slate-800/40 rounded-lg text-center">
                  <span className="text-xs text-slate-400">Passing Grade</span>
                  <p className="text-lg font-bold text-slate-800 dark:text-slate-200 mt-0.5">70%</p>
                </div>
              </div>

              <div className="pt-6 border-t border-slate-100 dark:border-slate-800 flex justify-end gap-2">
                <Button variant="outline" onClick={() => setSelectedQuiz(null)}>Cancel</Button>
                <Button className="bg-indigo-600 hover:bg-indigo-700 text-white" onClick={() => showToast("Simulating starting quiz attempt...", "info")}>
                  Start Quiz Attempt
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>
      </PageContainer>
    )
  }

  // ─────────────────────────────────────────────
  // Primary Tabs View
  // ─────────────────────────────────────────────

  return (
    <>
      <OfflineBanner />
      <PageContainer>
        <PageHeader
          title="Learning Management System"
          description="Manage courses, syllabus lessons, homework assignments, and quizzes."
          actions={
            <div className="flex gap-2">
              {activeTab === "courses" && (
                <Button
                  size="sm"
                  className="bg-indigo-600 text-white hover:bg-indigo-700"
                  onClick={() => setIsCourseOpen(true)}
                >
                  <PlusCircle className="mr-2 h-4 w-4" />
                  New Course
                </Button>
              )}
              {activeTab === "assignments" && (
                <Button
                  size="sm"
                  className="bg-indigo-600 text-white hover:bg-indigo-700"
                  onClick={() => setIsAssignOpen(true)}
                >
                  <PlusCircle className="mr-2 h-4 w-4" />
                  New Assignment
                </Button>
              )}
            </div>
          }
        />

        <CrudToolbar
          onSearch={setSearchQuery}
          searchPlaceholder="Search courses, assignments, quizzes..."
          canCreate={false} // Handle creation in page actions instead
        />

        <Tabs value={activeTab} onValueChange={setActiveTab} className="mt-4">
          <TabsList>
            <TabsTrigger value="courses">
              <BookOpen className="mr-2 h-4 w-4" />
              Courses
            </TabsTrigger>
            <TabsTrigger value="assignments">
              <ClipboardList className="mr-2 h-4 w-4" />
              Assignments
            </TabsTrigger>
            <TabsTrigger value="quizzes">
              <HelpCircle className="mr-2 h-4 w-4" />
              Quizzes
            </TabsTrigger>
          </TabsList>

          {/* ── Courses Tab ── */}
          <TabsContent value="courses" className="mt-4">
            <CrudTable
              columns={courseColumns}
              data={filteredCourses}
              isLoading={coursesLoading}
              error={coursesError ? coursesError.message : null}
              onRetry={refetchCourses}
              entityName="courses"
              emptyAction={
                <Button
                  size="sm"
                  className="bg-indigo-600 text-white hover:bg-indigo-700"
                  onClick={() => setIsCourseOpen(true)}
                >
                  <PlusCircle className="mr-2 h-4 w-4" />
                  Create First Course
                </Button>
              }
            />
          </TabsContent>

          {/* ── Assignments Tab ── */}
          <TabsContent value="assignments" className="mt-4">
            <CrudTable
              columns={assignmentColumns}
              data={filteredAssignments}
              isLoading={assignmentsLoading}
              error={assignmentsError ? assignmentsError.message : null}
              onRetry={refetchAssignments}
              entityName="assignments"
              emptyAction={
                <Button
                  size="sm"
                  className="bg-indigo-600 text-white hover:bg-indigo-700"
                  onClick={() => setIsAssignOpen(true)}
                >
                  <PlusCircle className="mr-2 h-4 w-4" />
                  Create First Assignment
                </Button>
              }
            />
          </TabsContent>

          {/* ── Quizzes Tab ── */}
          <TabsContent value="quizzes" className="mt-4">
            <CrudTable
              columns={quizColumns}
              data={filteredQuizzes}
              isLoading={quizzesLoading}
              error={quizzesError ? quizzesError.message : null}
              onRetry={refetchQuizzes}
              entityName="quizzes"
            />
          </TabsContent>
        </Tabs>

        {/* ── Create Course Drawer ── */}
        <CrudDrawer
          isOpen={isCourseOpen}
          onClose={closeCourseDrawer}
          title="Create New Course"
          isSubmitting={createCourseMutation.isPending}
          onSubmit={handleCreateCourse}
        >
          <div className="space-y-1.5">
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">
              Course Title <span className="text-red-500">*</span>
            </label>
            <Input
              value={courseTitle}
              onChange={(e) => setCourseTitle(e.target.value)}
              placeholder="e.g. Introduction to Algebra"
              autoFocus
            />
            {courseTitleError && (
              <p role="alert" className="text-xs text-red-600 dark:text-red-400">
                {courseTitleError}
              </p>
            )}
          </div>

          <TextareaInput
            id="course-desc"
            label="Description (optional)"
            value={courseDesc}
            onChange={(e) => setCourseDesc(e.target.value)}
            placeholder="Brief overview of the course content..."
          />
        </CrudDrawer>

        {/* ── Create Assignment Drawer ── */}
        <CrudDrawer
          isOpen={isAssignOpen}
          onClose={closeAssignDrawer}
          title="Create New Assignment"
          isSubmitting={createAssignmentMutation.isPending}
          onSubmit={handleCreateAssignment}
        >
          <div className="space-y-1.5">
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">
              Assignment Title <span className="text-red-500">*</span>
            </label>
            <Input
              value={assignTitle}
              onChange={(e) => setAssignTitle(e.target.value)}
              placeholder="e.g. Chapter 3 Problem Set"
              autoFocus
            />
            {assignTitleError && (
              <p role="alert" className="text-xs text-red-600 dark:text-red-400">
                {assignTitleError}
              </p>
            )}
          </div>

          <TextareaInput
            id="assign-desc"
            label="Description (optional)"
            value={assignDesc}
            onChange={(e) => setAssignDesc(e.target.value)}
            placeholder="Instructions and submission guidelines..."
          />
        </CrudDrawer>

        {toast && (
          <Toast message={toast.message} type={toast.type} onClose={() => setToast(null)} />
        )}
      </PageContainer>
    </>
  )
}
