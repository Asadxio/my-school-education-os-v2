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
  CardContent
} from "../../../components/ui"
import { 
  File, 
  Upload, 
  Download, 
  PlusCircle,
  Lock
} from "lucide-react"
import { enterpriseFetch } from "../../../lib/api-client"

interface Document {
  id: string
  title: string
  file_name: string
  file_size_bytes: number
  mime_type: string
  uploaded_at: string
}

export default function DocumentsPage() {
  const [loading, setLoading] = React.useState(true)
  const [documents, setDocuments] = React.useState<Document[]>([])
  const [toastMessage, setToastMessage] = React.useState<string | null>(null)
  const [toastType, setToastType] = React.useState<"success" | "error">("success")

  const [drawerOpen, setDrawerOpen] = React.useState(false)
  const [formData, setFormData] = React.useState<any>({})

  const loadDocuments = React.useCallback(async () => {
    setLoading(true)
    try {
      const res = await enterpriseFetch("/api/v1/documents").catch(() => [])
      setDocuments(Array.isArray(res) ? res : [])
    } catch (err: any) {
      setToastMessage("Failed to load documents: " + err.message)
      setToastType("error")
    } finally {
      setLoading(false)
    }
  }, [])

  React.useEffect(() => {
    loadDocuments()
  }, [loadDocuments])

  const handleUploadDocument = async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      await enterpriseFetch("/api/v1/documents", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(formData)
      })

      setToastMessage("Document uploaded successfully")
      setToastType("success")
      setDrawerOpen(false)
      setFormData({})
      loadDocuments()
    } catch (err: any) {
      setToastMessage(err.message || "Failed to upload document")
      setToastType("error")
    }
  }

  return (
    <PageContainer>
      <PageHeader 
        title="Encrypted Document Vault" 
        subtitle="Upload student certificates, staff documents, and secure tenant attachments."
      >
        <Button onClick={() => setDrawerOpen(true)}>
          <Upload className="mr-2 h-4 w-4" /> Upload Document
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
        <Card>
          <CardContent className="p-6">
            <DataTable 
              columns={[
                { header: "Document Title", accessorKey: "title" },
                { header: "File Name", accessorKey: "file_name" },
                { header: "MIME Type", accessorKey: "mime_type" },
                { 
                  header: "Size (KB)", 
                  cell: (row: Document) => `${Math.round((row.file_size_bytes || 0) / 1024)} KB` 
                }
              ]}
              data={documents}
            />
          </CardContent>
        </Card>
      )}

      <Drawer open={drawerOpen} onClose={() => setDrawerOpen(false)} title="Upload Secure Document">
        <form onSubmit={handleUploadDocument} className="space-y-4 p-4">
          <div>
            <label className="block text-sm font-medium mb-1">Document Title</label>
            <Input 
              required
              value={formData.title || ""} 
              onChange={(e) => setFormData({ ...formData, title: e.target.value })} 
              placeholder="e.g. Birth Certificate"
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">File Name</label>
            <Input 
              required
              value={formData.file_name || ""} 
              onChange={(e) => setFormData({ ...formData, file_name: e.target.value })} 
              placeholder="e.g. birth_certificate.pdf"
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">MIME Type</label>
            <Input 
              required
              value={formData.mime_type || "application/pdf"} 
              onChange={(e) => setFormData({ ...formData, mime_type: e.target.value })} 
            />
          </div>
          <div className="flex justify-end gap-2 pt-4">
            <Button variant="outline" type="button" onClick={() => setDrawerOpen(false)}>
              Cancel
            </Button>
            <Button type="submit">Upload</Button>
          </div>
        </form>
      </Drawer>
    </PageContainer>
  )
}
