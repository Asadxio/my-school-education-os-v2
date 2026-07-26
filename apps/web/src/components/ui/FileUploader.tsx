"use client"

import * as React from "react"
import { cn } from "../../lib/utils"
import { Upload, X, File, CheckCircle, AlertCircle } from "lucide-react"

export interface FileUploaderProps {
  /** Accepted MIME types, e.g. "image/*,.pdf" */
  accept?: string
  /** Whether multiple files are accepted */
  multiple?: boolean
  /** Max file size in bytes */
  maxSizeBytes?: number
  /** Called with selected files */
  onFilesSelected?: (files: File[]) => void
  /** True while uploading */
  isUploading?: boolean
  /** Upload error message */
  error?: string
  /** Upload success message */
  successMessage?: string
  className?: string
  /** Label shown in drop zone */
  label?: string
}

interface FileEntry {
  file: File
  id: string
  status: "pending" | "uploading" | "success" | "error"
  error?: string
}

/**
 * FileUploader — drag-and-drop file upload component.
 *
 * Supports:
 * - Drag & drop or click-to-browse
 * - File type and size validation
 * - Multi-file selection
 * - Preview list with remove
 *
 * Usage:
 *   <FileUploader accept=".pdf,image/*" maxSizeBytes={5 * 1024 * 1024}
 *     onFilesSelected={handleFiles} />
 */
export function FileUploader({
  accept,
  multiple = false,
  maxSizeBytes = 10 * 1024 * 1024, // 10 MB default
  onFilesSelected,
  isUploading = false,
  error,
  successMessage,
  className,
  label = "Drag & drop files here, or click to browse",
}: FileUploaderProps) {
  const inputRef = React.useRef<HTMLInputElement>(null)
  const [isDragOver, setIsDragOver] = React.useState(false)
  const [files, setFiles] = React.useState<FileEntry[]>([])
  const [validationError, setValidationError] = React.useState<string>("")

  const MAX_MB = (maxSizeBytes / (1024 * 1024)).toFixed(0)

  const validateAndAddFiles = (incoming: FileList | null) => {
    if (!incoming) return
    setValidationError("")
    const newEntries: FileEntry[] = []
    const oversized: string[] = []

    Array.from(incoming).forEach((file) => {
      if (file.size > maxSizeBytes) {
        oversized.push(file.name)
      } else {
        newEntries.push({
          file,
          id: Math.random().toString(36).slice(2),
          status: "pending",
        })
      }
    })

    if (oversized.length > 0) {
      setValidationError(
        `${oversized.join(", ")} exceed${oversized.length === 1 ? "s" : ""} the ${MAX_MB} MB limit.`
      )
    }

    if (newEntries.length > 0) {
      const updated = multiple ? [...files, ...newEntries] : newEntries
      setFiles(updated)
      onFilesSelected?.(updated.map((e) => e.file))
    }
  }

  const removeFile = (id: string) => {
    const updated = files.filter((f) => f.id !== id)
    setFiles(updated)
    onFilesSelected?.(updated.map((e) => e.file))
  }

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault()
    setIsDragOver(false)
    validateAndAddFiles(e.dataTransfer.files)
  }

  const formatSize = (bytes: number) => {
    if (bytes < 1024) return `${bytes} B`
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
  }

  return (
    <div className={cn("space-y-3", className)}>
      {/* Drop Zone */}
      <div
        role="button"
        tabIndex={0}
        aria-label="File upload area"
        onClick={() => inputRef.current?.click()}
        onKeyDown={(e) => e.key === "Enter" && inputRef.current?.click()}
        onDragOver={(e) => { e.preventDefault(); setIsDragOver(true) }}
        onDragLeave={() => setIsDragOver(false)}
        onDrop={handleDrop}
        className={cn(
          "flex flex-col items-center justify-center gap-2 rounded-lg border-2 border-dashed p-8 cursor-pointer transition-colors text-center",
          isDragOver
            ? "border-indigo-500 bg-indigo-50 dark:bg-indigo-950/30"
            : "border-slate-300 dark:border-slate-700 hover:border-indigo-400 hover:bg-slate-50 dark:hover:bg-slate-800/50"
        )}
      >
        <Upload className="h-8 w-8 text-slate-400 dark:text-slate-500" aria-hidden="true" />
        <div>
          <p className="text-sm font-medium text-slate-700 dark:text-slate-300">{label}</p>
          <p className="text-xs text-slate-400 dark:text-slate-500 mt-0.5">
            Max size: {MAX_MB} MB
            {accept && ` · Accepted: ${accept}`}
          </p>
        </div>
        <input
          ref={inputRef}
          type="file"
          accept={accept}
          multiple={multiple}
          className="sr-only"
          onChange={(e) => validateAndAddFiles(e.target.files)}
          aria-hidden="true"
        />
      </div>

      {/* Validation Error */}
      {(validationError || error) && (
        <div className="flex items-start gap-2 text-sm text-red-600 dark:text-red-400">
          <AlertCircle className="h-4 w-4 flex-shrink-0 mt-0.5" aria-hidden="true" />
          <span role="alert">{validationError || error}</span>
        </div>
      )}

      {/* Success */}
      {successMessage && !error && (
        <div className="flex items-center gap-2 text-sm text-emerald-600 dark:text-emerald-400">
          <CheckCircle className="h-4 w-4 flex-shrink-0" aria-hidden="true" />
          <span>{successMessage}</span>
        </div>
      )}

      {/* File List */}
      {files.length > 0 && (
        <ul className="space-y-2" aria-label="Selected files">
          {files.map((entry) => (
            <li
              key={entry.id}
              className="flex items-center gap-3 rounded-md border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 px-3 py-2"
            >
              <File className="h-4 w-4 flex-shrink-0 text-indigo-500" aria-hidden="true" />
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium text-slate-800 dark:text-slate-200 truncate">
                  {entry.file.name}
                </p>
                <p className="text-xs text-slate-400">{formatSize(entry.file.size)}</p>
              </div>
              <button
                type="button"
                onClick={() => removeFile(entry.id)}
                className="text-slate-400 hover:text-red-500 transition-colors"
                aria-label={`Remove ${entry.file.name}`}
              >
                <X className="h-4 w-4" />
              </button>
            </li>
          ))}
        </ul>
      )}

      {/* Uploading indicator */}
      {isUploading && (
        <div className="flex items-center gap-2 text-sm text-indigo-600 dark:text-indigo-400">
          <div className="h-4 w-4 animate-spin rounded-full border-2 border-indigo-600 border-t-transparent" aria-hidden="true" />
          <span>Uploading...</span>
        </div>
      )}
    </div>
  )
}
