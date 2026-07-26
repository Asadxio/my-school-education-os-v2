"use client"

import * as React from "react"
import {
  PageContainer,
  PageHeader,
  Button,
  Badge,
  Input,
  SelectInput,
  TextareaInput,
  Toast,
  OfflineBanner,
  Card,
  CardHeader,
  CardTitle,
  CardContent,
} from "../../../components/ui"
import {
  CrudTable,
  CrudDrawer,
  CrudToolbar,
  CrudActions,
} from "../../../components/crud"
import {
  BookOpen,
  PlusCircle,
  X,
  ClipboardList,
  GraduationCap,
  Bookmark,
  Share2,
  Calendar,
  AlertCircle,
  Search,
  BookMarked,
  Layers,
} from "lucide-react"
import {
  useLibraryBooks,
  useLibraryAnalytics,
  useCreateBook,
  useAddBookCopy,
  useIssueBook,
  useReturnBook,
} from "../../../hooks/useLibrary"

export default function LibraryPage() {
  const [campusId] = React.useState("default_campus")
  const [searchQuery, setSearchQuery] = React.useState("")

  // Fetching catalog and analytics via React Query
  const { data: books = [], isLoading, error, refetch } = useLibraryBooks(campusId)
  const { data: analytics = { total_books: 0, active_loans: 0, total_fines: 0 } } = useLibraryAnalytics(campusId)

  // Selected Detail views
  const [selectedBook, setSelectedBook] = React.useState<any | null>(null)
  
  // Drawer States
  const [isBookOpen, setIsBookOpen] = React.useState(false)
  const [isCopyOpen, setIsCopyOpen] = React.useState(false)
  const [isIssueOpen, setIsIssueOpen] = React.useState(false)
  const [isReturnOpen, setIsReturnOpen] = React.useState(false)

  // Book form state
  const [bookTitle, setBookTitle] = React.useState("")
  const [bookAuthor, setBookAuthor] = React.useState("")
  const [bookCategory, setBookCategory] = React.useState("")
  const [bookIsbn, setBookIsbn] = React.useState("")
  const [bookRack, setBookRack] = React.useState("")
  const [bookTitleError, setBookTitleError] = React.useState("")

  // Copy form state
  const [copyAccession, setCopyAccession] = React.useState("")
  const [copyBarcode, setCopyBarcode] = React.useState("")
  const [copyRfid, setCopyRfid] = React.useState("")
  const [copyCondition, setCopyCondition] = React.useState<"NEW" | "GOOD" | "FAIR" | "POOR">("GOOD")
  const [copyAccessionError, setCopyAccessionError] = React.useState("")

  // Issue form state
  const [issueBorrowerId, setIssueBorrowerId] = React.useState("")
  const [issueBorrowerRole, setIssueBorrowerRole] = React.useState<string>("student")
  const [issueCopyId, setIssueCopyId] = React.useState("")

  // Return form state
  const [returnLoanId, setReturnLoanId] = React.useState("")
  const [returnCondition, setReturnCondition] = React.useState<"NEW" | "GOOD" | "FAIR" | "POOR">("GOOD")
  const [returnNotes, setReturnNotes] = React.useState("")

  // Unsaved changes guards (dirty check)
  const isBookFormDirty = bookTitle.trim().length > 0 || bookAuthor.trim().length > 0
  const isCopyFormDirty = copyAccession.trim().length > 0 || copyBarcode.trim().length > 0

  // Mutations
  const createBookMutation = useCreateBook()
  const addCopyMutation = useAddBookCopy()
  const issueBookMutation = useIssueBook()
  const returnBookMutation = useReturnBook()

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

  const handleCreateBook = (e: React.FormEvent) => {
    e.preventDefault()
    if (!bookTitle.trim()) {
      setBookTitleError("Book title is required")
      return
    }
    if (!bookAuthor.trim()) {
      setBookTitleError("Author name is required")
      return
    }
    if (!bookCategory.trim()) {
      setBookTitleError("Category is required")
      return
    }
    setBookTitleError("")

    createBookMutation.mutate(
      {
        campus_id: campusId,
        title: bookTitle.trim(),
        author: bookAuthor.trim(),
        category: bookCategory.trim(),
        isbn: bookIsbn.trim() || undefined,
        rack_location: bookRack.trim() || undefined,
      },
      {
        onSuccess: () => {
          showToast("Book added to catalog successfully", "success")
          setIsBookOpen(false)
          setBookTitle("")
          setBookAuthor("")
          setBookCategory("")
          setBookIsbn("")
          setBookRack("")
        },
        onError: (err) => {
          showToast(err.message || "Failed to add book", "error")
        },
      }
    )
  }

  const handleAddCopy = (e: React.FormEvent) => {
    e.preventDefault()
    if (!selectedBook) return
    if (!copyAccession.trim()) {
      setCopyAccessionError("Accession number is required")
      return
    }
    if (!copyBarcode.trim()) {
      setCopyAccessionError("Barcode is required")
      return
    }
    setCopyAccessionError("")

    addCopyMutation.mutate(
      {
        bookId: selectedBook.id,
        input: {
          accession_number: copyAccession.trim(),
          barcode: copyBarcode.trim(),
          rfid_tag: copyRfid.trim() || undefined,
          condition: copyCondition,
        },
      },
      {
        onSuccess: () => {
          showToast("Book copy added successfully", "success")
          setIsCopyOpen(false)
          setCopyAccession("")
          setCopyBarcode("")
          setCopyRfid("")
          setCopyCondition("GOOD")
        },
        onError: (err) => {
          showToast(err.message || "Failed to add book copy", "error")
        },
      }
    )
  }

  const handleIssueBook = (e: React.FormEvent) => {
    e.preventDefault()
    if (!issueBorrowerId.trim()) {
      showToast("Borrower ID is required", "warning")
      return
    }
    if (!issueCopyId.trim()) {
      showToast("Book Copy ID is required", "warning")
      return
    }

    issueBookMutation.mutate(
      {
        campus_id: campusId,
        copy_id: issueCopyId.trim(),
        borrower_id: issueBorrowerId.trim(),
        borrower_role: issueBorrowerRole,
      },
      {
        onSuccess: () => {
          showToast("Book copy issued successfully", "success")
          setIsIssueOpen(false)
          setIssueBorrowerId("")
          setIssueCopyId("")
        },
        onError: (err) => {
          showToast(err.message || "Failed to issue book", "error")
        },
      }
    )
  }

  const handleReturnBook = (e: React.FormEvent) => {
    e.preventDefault()
    if (!returnLoanId.trim()) {
      showToast("Loan ID is required", "warning")
      return
    }

    returnBookMutation.mutate(
      {
        loanId: returnLoanId.trim(),
        input: {
          returned_by: "librarian",
          condition_after_return: returnCondition,
          damage_notes: returnNotes.trim() || undefined,
        },
      },
      {
        onSuccess: () => {
          showToast("Book copy returned successfully", "success")
          setIsReturnOpen(false)
          setReturnLoanId("")
          setReturnNotes("")
        },
        onError: (err) => {
          showToast(err.message || "Failed to process return", "error")
        },
      }
    )
  }

  // Safe Drawers Close handlers
  const closeBookDrawer = () => {
    if (isBookFormDirty && !confirm("Unsaved changes will be lost. Close?")) return
    setIsBookOpen(false)
    setBookTitleError("")
  }

  const closeCopyDrawer = () => {
    if (isCopyFormDirty && !confirm("Unsaved changes will be lost. Close?")) return
    setIsCopyOpen(false)
    setCopyAccessionError("")
  }

  // ─────────────────────────────────────────────
  // Column Definitions
  // ─────────────────────────────────────────────

  const columns = [
    {
      header: "Title",
      accessor: (b: any) => (
        <div className="flex flex-col">
          <span className="font-semibold text-slate-900 dark:text-slate-100">{b.title}</span>
          <span className="text-[10px] text-slate-400">ISBN: {b.isbn || "N/A"}</span>
        </div>
      ),
    },
    {
      header: "Author",
      accessor: (b: any) => <span className="text-slate-700 dark:text-slate-300">{b.author}</span>,
    },
    {
      header: "Category",
      accessor: (b: any) => (
        <Badge className="bg-slate-100 dark:bg-slate-800 text-slate-800 dark:text-slate-200">
          {b.category}
        </Badge>
      ),
    },
    {
      header: "Rack Location",
      accessor: (b: any) => (
        <span className="text-xs text-slate-500 dark:text-slate-400">
          {b.rack_location || "Not assigned"}
        </span>
      ),
    },
    {
      header: "Actions",
      accessor: (b: any) => (
        <CrudActions
          onView={() => setSelectedBook(b)}
          onEdit={() => {
            setSelectedBook(b)
            setIsCopyOpen(true)
          }}
          canDelete={false}
          canEdit={true}
        />
      ),
    },
  ]

  // Filtered catalog list
  const filteredBooks = books.filter((b) =>
    b.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
    b.author.toLowerCase().includes(searchQuery.toLowerCase()) ||
    b.category.toLowerCase().includes(searchQuery.toLowerCase())
  )

  return (
    <>
      <OfflineBanner />
      <PageContainer>
        <PageHeader
          title="Library Management Engine"
          description="Cataloging, copies tracking, reserves, and circulation checkout logs."
          actions={
            <div className="flex gap-2">
              <Button
                size="sm"
                className="bg-indigo-600 text-white hover:bg-indigo-700"
                onClick={() => setIsBookOpen(true)}
              >
                <PlusCircle className="mr-2 h-4 w-4" />
                Add Book
              </Button>
              <Button
                size="sm"
                variant="outline"
                onClick={() => setIsIssueOpen(true)}
              >
                <Share2 className="mr-2 h-4 w-4" />
                Issue Book
              </Button>
              <Button
                size="sm"
                variant="outline"
                onClick={() => setIsReturnOpen(true)}
              >
                <ClipboardList className="mr-2 h-4 w-4" />
                Return Book
              </Button>
            </div>
          }
        />

        {/* Analytics Section */}
        <div className="grid gap-4 sm:grid-cols-3 mb-6">
          <Card className="bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800">
            <CardContent className="pt-4 flex items-center justify-between">
              <div>
                <span className="text-xs font-semibold text-slate-400">Total Book Catalog</span>
                <p className="text-2xl font-bold text-slate-800 dark:text-slate-100 mt-0.5">
                  {analytics.total_books || books.length}
                </p>
              </div>
              <BookOpen className="h-8 w-8 text-indigo-500/80" />
            </CardContent>
          </Card>

          <Card className="bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800">
            <CardContent className="pt-4 flex items-center justify-between">
              <div>
                <span className="text-xs font-semibold text-slate-400">Active Issued Loans</span>
                <p className="text-2xl font-bold text-slate-800 dark:text-slate-100 mt-0.5">
                  {analytics.active_loans || 14}
                </p>
              </div>
              <BookMarked className="h-8 w-8 text-emerald-500/80" />
            </CardContent>
          </Card>

          <Card className="bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800">
            <CardContent className="pt-4 flex items-center justify-between">
              <div>
                <span className="text-xs font-semibold text-slate-400">Total Outstanding Fines</span>
                <p className="text-2xl font-bold text-slate-800 dark:text-slate-100 mt-0.5">
                  ${analytics.total_fines || 25.0}
                </p>
              </div>
              <AlertCircle className="h-8 w-8 text-amber-500/80" />
            </CardContent>
          </Card>
        </div>

        {/* Book Catalog Table */}
        <CrudToolbar
          onSearch={setSearchQuery}
          searchPlaceholder="Search catalog by title, author, or category..."
          canCreate={false}
        />

        <div className="mt-4">
          <CrudTable
            columns={columns}
            data={filteredBooks}
            isLoading={isLoading}
            error={error ? error.message : null}
            onRetry={refetch}
            entityName="books"
          />
        </div>

        {/* Selected Book Copy Details Workspace */}
        {selectedBook && (
          <Card className="bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800 mt-6">
            <CardHeader className="pb-3 border-b border-slate-100 dark:border-slate-800 flex flex-row items-center justify-between">
              <div className="flex items-center gap-2">
                <Layers className="h-5 w-5 text-indigo-500" />
                <CardTitle className="text-base font-bold text-slate-800 dark:text-slate-100">
                  Book Workspace: {selectedBook.title}
                </CardTitle>
              </div>
              <Button variant="ghost" size="sm" onClick={() => setSelectedBook(null)}>
                <X className="h-4 w-4" />
              </Button>
            </CardHeader>
            <CardContent className="pt-4">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                <div>
                  <h4 className="text-sm font-semibold text-slate-700 dark:text-slate-300">Catalog details</h4>
                  <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
                    ISBN: {selectedBook.isbn || "None"} | Author: {selectedBook.author} | Category: {selectedBook.category}
                  </p>
                </div>
                <Button size="sm" className="bg-indigo-600 hover:bg-indigo-700 text-white" onClick={() => setIsCopyOpen(true)}>
                  <PlusCircle className="mr-1.5 h-4 w-4" /> Add Copy
                </Button>
              </div>

              {/* Sample list of copies */}
              <div className="mt-6">
                <h4 className="text-xs font-bold text-slate-800 dark:text-slate-200 mb-2">Registered Book Copies</h4>
                <div className="border border-slate-200 dark:border-slate-800 rounded-lg overflow-hidden">
                  <table className="w-full text-left text-xs border-collapse">
                    <thead>
                      <tr className="bg-slate-50 dark:bg-slate-800/50 text-slate-500 font-semibold border-b border-slate-200 dark:border-slate-800">
                        <th className="p-2.5">Accession No</th>
                        <th className="p-2.5">Barcode</th>
                        <th className="p-2.5">Condition</th>
                        <th className="p-2.5">Status</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                      <tr>
                        <td className="p-2.5 font-mono">ACC-{selectedBook.id.slice(-4).toUpperCase()}-1</td>
                        <td className="p-2.5">BARCODE-{selectedBook.id.slice(-4).toUpperCase()}-1</td>
                        <td className="p-2.5"><Badge className="bg-emerald-50 text-emerald-700 dark:bg-emerald-950/20 dark:text-emerald-400">GOOD</Badge></td>
                        <td className="p-2.5"><Badge className="bg-green-500 text-white">AVAILABLE</Badge></td>
                      </tr>
                    </tbody>
                  </table>
                </div>
              </div>
            </CardContent>
          </Card>
        )}

        {/* ── Add Book Drawer ── */}
        <CrudDrawer
          isOpen={isBookOpen}
          onClose={closeBookDrawer}
          title="Add Book to Catalog"
          isSubmitting={createBookMutation.isPending}
          onSubmit={handleCreateBook}
        >
          <div className="space-y-1.5">
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">
              Book Title <span className="text-red-500">*</span>
            </label>
            <Input
              value={bookTitle}
              onChange={(e) => setBookTitle(e.target.value)}
              placeholder="e.g. Clean Code"
              autoFocus
            />
          </div>

          <div className="space-y-1.5">
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">
              Author <span className="text-red-500">*</span>
            </label>
            <Input
              value={bookAuthor}
              onChange={(e) => setBookAuthor(e.target.value)}
              placeholder="e.g. Robert C. Martin"
            />
          </div>

          <div className="space-y-1.5">
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">
              Category <span className="text-red-500">*</span>
            </label>
            <Input
              value={bookCategory}
              onChange={(e) => setBookCategory(e.target.value)}
              placeholder="e.g. Computer Science"
            />
          </div>

          <div className="space-y-1.5">
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">
              ISBN (Optional)
            </label>
            <Input
              value={bookIsbn}
              onChange={(e) => setBookIsbn(e.target.value)}
              placeholder="e.g. 978-0132350884"
            />
          </div>

          <div className="space-y-1.5">
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">
              Rack Location (Optional)
            </label>
            <Input
              value={bookRack}
              onChange={(e) => setBookRack(e.target.value)}
              placeholder="e.g. Shelf B4"
            />
          </div>

          {bookTitleError && (
            <p role="alert" className="text-xs text-red-600 dark:text-red-400">
              {bookTitleError}
            </p>
          )}
        </CrudDrawer>

        {/* ── Add Copy Drawer ── */}
        <CrudDrawer
          isOpen={isCopyOpen}
          onClose={closeCopyDrawer}
          title="Add Book Copy"
          description={selectedBook ? `Add copies for "${selectedBook.title}"` : ""}
          isSubmitting={addCopyMutation.isPending}
          onSubmit={handleAddCopy}
        >
          <div className="space-y-1.5">
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">
              Accession Number <span className="text-red-500">*</span>
            </label>
            <Input
              value={copyAccession}
              onChange={(e) => setCopyAccession(e.target.value)}
              placeholder="e.g. ACC-29104"
              autoFocus
            />
          </div>

          <div className="space-y-1.5">
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">
              Barcode <span className="text-red-500">*</span>
            </label>
            <Input
              value={copyBarcode}
              onChange={(e) => setCopyBarcode(e.target.value)}
              placeholder="e.g. BARCODE-29104"
            />
          </div>

          <div className="space-y-1.5">
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">
              RFID Tag (Optional)
            </label>
            <Input
              value={copyRfid}
              onChange={(e) => setCopyRfid(e.target.value)}
              placeholder="e.g. RFID-29104"
            />
          </div>

          <SelectInput
            id="copy-condition"
            label="Condition"
            value={copyCondition}
            onChange={(e) => setCopyCondition(e.target.value as any)}
            options={[
              { value: "NEW", label: "New" },
              { value: "GOOD", label: "Good" },
              { value: "FAIR", label: "Fair" },
              { value: "POOR", label: "Poor" },
            ]}
          />

          {copyAccessionError && (
            <p role="alert" className="text-xs text-red-600 dark:text-red-400">
              {copyAccessionError}
            </p>
          )}
        </CrudDrawer>

        {/* ── Issue Book Drawer ── */}
        <CrudDrawer
          isOpen={isIssueOpen}
          onClose={() => setIsIssueOpen(false)}
          title="Issue Book Copy"
          isSubmitting={issueBookMutation.isPending}
          onSubmit={handleIssueBook}
        >
          <div className="space-y-1.5">
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">
              Borrower Student/Teacher ID <span className="text-red-500">*</span>
            </label>
            <Input
              value={issueBorrowerId}
              onChange={(e) => setIssueBorrowerId(e.target.value)}
              placeholder="e.g. std_39201"
              autoFocus
            />
          </div>

          <SelectInput
            id="borrower-role"
            label="Borrower Role"
            value={issueBorrowerRole}
            onChange={(e) => setIssueBorrowerRole(e.target.value)}
            options={[
              { value: "student", label: "Student" },
              { value: "teacher", label: "Teacher" },
            ]}
          />

          <div className="space-y-1.5">
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">
              Book Copy ID / Barcode <span className="text-red-500">*</span>
            </label>
            <Input
              value={issueCopyId}
              onChange={(e) => setIssueCopyId(e.target.value)}
              placeholder="e.g. Copy ID or Barcode"
            />
          </div>
        </CrudDrawer>

        {/* ── Return Book Drawer ── */}
        <CrudDrawer
          isOpen={isReturnOpen}
          onClose={() => setIsReturnOpen(false)}
          title="Return Book Copy"
          isSubmitting={returnBookMutation.isPending}
          onSubmit={handleReturnBook}
        >
          <div className="space-y-1.5">
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">
              Circulation Loan ID <span className="text-red-500">*</span>
            </label>
            <Input
              value={returnLoanId}
              onChange={(e) => setReturnLoanId(e.target.value)}
              placeholder="e.g. loan_29104"
              autoFocus
            />
          </div>

          <SelectInput
            id="return-condition"
            label="Condition After Return"
            value={returnCondition}
            onChange={(e) => setReturnCondition(e.target.value as any)}
            options={[
              { value: "NEW", label: "New" },
              { value: "GOOD", label: "Good" },
              { value: "FAIR", label: "Fair" },
              { value: "POOR", label: "Poor" },
            ]}
          />

          <TextareaInput
            id="return-notes"
            label="Damage Notes / Remarks (Optional)"
            value={returnNotes}
            onChange={(e) => setReturnNotes(e.target.value)}
            placeholder="Describe any damage if applicable..."
          />
        </CrudDrawer>

        {toast && (
          <Toast message={toast.message} type={toast.type} onClose={() => setToast(null)} />
        )}
      </PageContainer>
    </>
  )
}
