"use client"

import React, { useState, useEffect } from "react"
import { 
  Globe, Paintbrush, FileText, Upload, Save, Play, CheckCircle, RefreshCw,
  ArrowLeft, RotateCcw, AlertTriangle, ShieldCheck, Mail, Eye
} from "lucide-react"

export default function BrandingSettings() {
  const [activeTab, setActiveTab] = useState<"general" | "theme" | "domains" | "emails">("general")
  const [unsavedChanges, setUnsavedChanges] = useState(false)
  const [saving, setSaving] = useState(false)

  // 1. General & Brand Config
  const [brand, setBrand] = useState({
    app_name: "Education OS",
    short_name: "EdOS",
    logo_url: "/assets/logo.png",
    dark_logo_url: "/assets/logo-dark.png",
    favicon_url: "/favicon.ico",
    splash_screen_url: "/assets/splash.png",
    login_background_url: "",
    email_header_url: "",
    footer_text: "© 2026 Education OS Platform",
    support_url: "https://support.educationos.com",
    privacy_policy_url: "https://educationos.com/privacy",
    terms_url: "https://educationos.com/terms",
    contact_info: { email: "admin@school.edu", phone: "123-456-7890" }
  })

  // 2. Theme Staging State
  const [theme, setTheme] = useState({
    primary_color: "#4F46E5",
    secondary_color: "#06B6D4",
    accent_color: "#F59E0B",
    typography: "Inter",
    light_theme: {},
    dark_theme: {}
  })

  // Staging controls
  const [history, setHistory] = useState([
    { version: 1, status: "published", primary_color: "#4F46E5", secondary_color: "#06B6D4", created_at: "2026-07-27" }
  ])
  const [selectedVersion, setSelectedVersion] = useState<number>(1)

  // 3. Custom Domain State
  const [domains, setDomains] = useState([
    { id: "dom-1", domain: "portal.school.edu", is_subdomain: false, is_primary: true, ssl_status: "ACTIVE", verification_status: "VERIFIED", verification_token: "edos-verification-abc123xyz" }
  ])
  const [newDomain, setNewDomain] = useState("")

  const markDirty = () => setUnsavedChanges(true)

  const handleSaveGeneral = async () => {
    setSaving(true)
    setTimeout(() => {
      setSaving(false)
      setUnsavedChanges(false)
      alert("General brand configs saved successfully!")
    }, 1000)
  }

  const handleCreateDraft = () => {
    setHistory(prev => [
      ...prev,
      { version: prev.length + 1, status: "draft", primary_color: theme.primary_color, secondary_color: theme.secondary_color, created_at: new Date().toISOString().split("T")[0] }
    ])
    alert("New theme version draft saved!")
  }

  const handleStagePreview = (version: number) => {
    setHistory(prev => prev.map(h => {
      if (h.version === version) return { ...h, status: "preview" }
      if (h.status === "preview") return { ...h, status: "draft" }
      return h
    }))
    alert(`Theme version ${version} is now staged for sandboxed preview.`)
  }

  const handlePublishTheme = (version: number) => {
    setHistory(prev => prev.map(h => {
      if (h.version === version) return { ...h, status: "published" }
      if (h.status === "published") return { ...h, status: "archived" }
      return h
    }))
    alert(`Theme version ${version} has been published live. resolved_brand cache invalidated.`)
  }

  const handleRollback = (version: number) => {
    setHistory(prev => [
      ...prev,
      { version: prev.length + 1, status: "published", primary_color: prev.find(p => p.version === version)?.primary_color || "#4F46E5", secondary_color: prev.find(p => p.version === version)?.secondary_color || "#06B6D4", created_at: new Date().toISOString().split("T")[0] }
    ].map(h => {
      if (h.status === "published" && h.version !== (prev.length + 1)) return { ...h, status: "archived" }
      return h
    }))
    alert(`Rolled back successfully to properties of version ${version}.`)
  }

  const handleAddDomain = () => {
    if (!newDomain.trim()) return
    setDomains(prev => [
      ...prev,
      { id: `dom-${Date.now()}`, domain: newDomain, is_subdomain: false, is_primary: false, ssl_status: "PENDING", verification_status: "PENDING", verification_token: `edos-verification-${Math.random().toString(36).substring(7)}` }
    ])
    setNewDomain("")
  }

  const handleVerifyDomain = (id: string) => {
    setDomains(prev => prev.map(d => {
      if (d.id === id) return { ...d, verification_status: "VERIFIED", ssl_status: "ACTIVE" }
      return d
    }))
  }

  const handleDeleteDomain = (id: string) => {
    setDomains(prev => prev.filter(d => d.id !== id))
  }

  const handleSetPrimaryDomain = (id: string) => {
    setDomains(prev => prev.map(d => {
      if (d.id === id) return { ...d, is_primary: true }
      return { ...d, is_primary: false }
    }))
  }

  // Handle unload warn
  useEffect(() => {
    const handleBeforeUnload = (e: BeforeUnloadEvent) => {
      if (unsavedChanges) {
        e.preventDefault()
        e.returnValue = ""
      }
    }
    window.addEventListener("beforeunload", handleBeforeUnload)
    return () => window.removeEventListener("beforeunload", handleBeforeUnload)
  }, [unsavedChanges])

  return (
    <div className="min-h-screen bg-[#0B0F19] text-gray-100 p-8 font-sans">
      <div className="flex justify-between items-center mb-8 border-b border-gray-800 pb-6">
        <div>
          <h1 className="text-3xl font-extrabold bg-clip-text text-transparent bg-gradient-to-r from-teal-400 via-emerald-400 to-indigo-400">
            Platform Branding & White-Label
          </h1>
          <p className="text-gray-400 mt-1 text-sm">Customize application assets, themes, color palettes, custom domains, and branded emails.</p>
        </div>
        {unsavedChanges && (
          <div className="flex items-center gap-3 bg-amber-500/10 border border-amber-500/30 px-4 py-2 rounded-xl text-amber-400 text-xs">
            <AlertTriangle className="w-4 h-4 animate-pulse" />
            <span>Unsaved Changes Detected</span>
          </div>
        )}
      </div>

      {/* Tabs */}
      <div className="flex gap-4 mb-8">
        <button 
          onClick={() => setActiveTab("general")}
          className={`flex items-center gap-2 px-5 py-2.5 rounded-xl border text-sm font-medium transition-all ${
            activeTab === "general" 
              ? "bg-teal-500/10 border-teal-500/40 text-teal-400 shadow-lg shadow-teal-500/5" 
              : "bg-gray-900/40 border-gray-800 text-gray-400 hover:text-gray-200"
          }`}
        >
          <Globe className="w-4 h-4" />
          General & Assets
        </button>
        <button 
          onClick={() => setActiveTab("theme")}
          className={`flex items-center gap-2 px-5 py-2.5 rounded-xl border text-sm font-medium transition-all ${
            activeTab === "theme" 
              ? "bg-teal-500/10 border-teal-500/40 text-teal-400 shadow-lg shadow-teal-500/5" 
              : "bg-gray-900/40 border-gray-800 text-gray-400 hover:text-gray-200"
          }`}
        >
          <Paintbrush className="w-4 h-4" />
          Theme Editor
        </button>
        <button 
          onClick={() => setActiveTab("domains")}
          className={`flex items-center gap-2 px-5 py-2.5 rounded-xl border text-sm font-medium transition-all ${
            activeTab === "domains" 
              ? "bg-teal-500/10 border-teal-500/40 text-teal-400 shadow-lg shadow-teal-500/5" 
              : "bg-gray-900/40 border-gray-800 text-gray-400 hover:text-gray-200"
          }`}
        >
          <Globe className="w-4 h-4" />
          Custom Domains
        </button>
        <button 
          onClick={() => setActiveTab("emails")}
          className={`flex items-center gap-2 px-5 py-2.5 rounded-xl border text-sm font-medium transition-all ${
            activeTab === "emails" 
              ? "bg-teal-500/10 border-teal-500/40 text-teal-400 shadow-lg shadow-teal-500/5" 
              : "bg-gray-900/40 border-gray-800 text-gray-400 hover:text-gray-200"
          }`}
        >
          <Mail className="w-4 h-4" />
          Branded Emails
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        
        {/* Main Editor Panel */}
        <div className="lg:col-span-2 bg-[#111625] border border-gray-800 rounded-2xl p-6 shadow-xl shadow-black/30">
          
          {/* TAB 1: GENERAL */}
          {activeTab === "general" && (
            <div className="space-y-6">
              <h2 className="text-xl font-bold text-white mb-4">Application Details</h2>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs text-gray-400 mb-1.5 uppercase font-semibold">App Title Name</label>
                  <input 
                    type="text" 
                    value={brand.app_name}
                    onChange={e => { setBrand({...brand, app_name: e.target.value}); markDirty(); }}
                    className="w-full bg-gray-900 border border-gray-800 rounded-xl px-4 py-2.5 text-sm text-gray-100 focus:outline-none focus:border-teal-500"
                  />
                </div>
                <div>
                  <label className="block text-xs text-gray-400 mb-1.5 uppercase font-semibold">Short Name / Code</label>
                  <input 
                    type="text" 
                    value={brand.short_name}
                    onChange={e => { setBrand({...brand, short_name: e.target.value}); markDirty(); }}
                    className="w-full bg-gray-900 border border-gray-800 rounded-xl px-4 py-2.5 text-sm text-gray-100 focus:outline-none focus:border-teal-500"
                  />
                </div>
              </div>

              <div>
                <h3 className="text-sm font-bold text-white mb-3">Asset Pipeline Upload</h3>
                <div className="grid grid-cols-2 gap-4">
                  <div className="border border-dashed border-gray-800 rounded-xl p-4 flex flex-col items-center justify-center bg-gray-900/20">
                    <Upload className="w-6 h-6 text-gray-500 mb-2" />
                    <span className="text-xs text-gray-400 font-semibold mb-1">Upload Brand Logo</span>
                    <span className="text-[10px] text-gray-600">JPEG/PNG/SVG, max 2MB</span>
                  </div>
                  <div className="border border-dashed border-gray-800 rounded-xl p-4 flex flex-col items-center justify-center bg-gray-900/20">
                    <Upload className="w-6 h-6 text-gray-500 mb-2" />
                    <span className="text-xs text-gray-400 font-semibold mb-1">Upload Favicon</span>
                    <span className="text-[10px] text-gray-600">ICO format, square</span>
                  </div>
                </div>
              </div>

              <div>
                <label className="block text-xs text-gray-400 mb-1.5 uppercase font-semibold">Footer Text Banner</label>
                <input 
                  type="text" 
                  value={brand.footer_text}
                  onChange={e => { setBrand({...brand, footer_text: e.target.value}); markDirty(); }}
                  className="w-full bg-gray-900 border border-gray-800 rounded-xl px-4 py-2.5 text-sm text-gray-100 focus:outline-none focus:border-teal-500"
                />
              </div>

              <div className="flex justify-end gap-3 pt-4 border-t border-gray-800">
                <button 
                  onClick={handleSaveGeneral}
                  disabled={saving}
                  className="flex items-center gap-2 px-5 py-2 bg-teal-500 hover:bg-teal-600 disabled:bg-teal-700 text-white font-bold rounded-xl text-sm transition-all"
                >
                  <Save className="w-4 h-4" />
                  {saving ? "Saving Changes..." : "Save Changes"}
                </button>
              </div>
            </div>
          )}

          {/* TAB 2: THEME */}
          {activeTab === "theme" && (
            <div className="space-y-6">
              <h2 className="text-xl font-bold text-white mb-4">Versioned Themes</h2>
              
              <div className="grid grid-cols-3 gap-4">
                <div>
                  <label className="block text-xs text-gray-400 mb-1.5 uppercase font-semibold">Primary Hex</label>
                  <div className="flex gap-2">
                    <input 
                      type="color" 
                      value={theme.primary_color}
                      onChange={e => { setTheme({...theme, primary_color: e.target.value}); markDirty(); }}
                      className="w-10 h-10 border-0 rounded bg-transparent cursor-pointer"
                    />
                    <input 
                      type="text" 
                      value={theme.primary_color}
                      onChange={e => { setTheme({...theme, primary_color: e.target.value}); markDirty(); }}
                      className="bg-gray-900 border border-gray-800 rounded-xl px-3 py-2 text-xs w-24 text-gray-200"
                    />
                  </div>
                </div>
                <div>
                  <label className="block text-xs text-gray-400 mb-1.5 uppercase font-semibold">Secondary Hex</label>
                  <div className="flex gap-2">
                    <input 
                      type="color" 
                      value={theme.secondary_color}
                      onChange={e => { setTheme({...theme, secondary_color: e.target.value}); markDirty(); }}
                      className="w-10 h-10 border-0 rounded bg-transparent cursor-pointer"
                    />
                    <input 
                      type="text" 
                      value={theme.secondary_color}
                      onChange={e => { setTheme({...theme, secondary_color: e.target.value}); markDirty(); }}
                      className="bg-gray-900 border border-gray-800 rounded-xl px-3 py-2 text-xs w-24 text-gray-200"
                    />
                  </div>
                </div>
                <div>
                  <label className="block text-xs text-gray-400 mb-1.5 uppercase font-semibold">Typography Family</label>
                  <select 
                    value={theme.typography} 
                    onChange={e => { setTheme({...theme, typography: e.target.value}); markDirty(); }}
                    className="bg-gray-900 border border-gray-800 rounded-xl px-3 py-2.5 text-xs text-gray-200 w-full"
                  >
                    <option value="Inter">Inter</option>
                    <option value="Roboto">Roboto</option>
                    <option value="Outfit">Outfit</option>
                    <option value="Plus Jakarta Sans">Plus Jakarta Sans</option>
                  </select>
                </div>
              </div>

              <div className="flex justify-between items-center pt-4 border-t border-gray-800">
                <button 
                  onClick={handleCreateDraft}
                  className="flex items-center gap-2 px-4 py-2 border border-gray-800 hover:border-gray-700 bg-gray-900 text-gray-200 font-bold rounded-xl text-xs transition-all"
                >
                  <RotateCcw className="w-4 h-4" />
                  Save Draft
                </button>
              </div>

              <div>
                <h3 className="text-sm font-bold text-white mb-3">Version History</h3>
                <div className="space-y-2.5">
                  {history.map(h => (
                    <div key={h.version} className="p-3 bg-gray-900/30 border border-gray-800 rounded-xl flex justify-between items-center text-xs">
                      <div>
                        <span className="font-bold text-white">Version {h.version}</span>
                        <span className="text-gray-500 mx-2">|</span>
                        <span className="text-gray-400">Created: {h.created_at}</span>
                        <div className="flex gap-2 mt-1">
                          <span className="px-1.5 py-0.5 rounded text-[10px] bg-gray-800 text-gray-300 uppercase">{h.status}</span>
                        </div>
                      </div>
                      <div className="flex gap-2">
                        {h.status === "draft" && (
                          <button 
                            onClick={() => handleStagePreview(h.version)}
                            className="px-3 py-1 bg-amber-500/10 hover:bg-amber-500/20 text-amber-400 border border-amber-500/20 rounded font-semibold text-[10px]"
                          >
                            Stage Preview
                          </button>
                        )}
                        {h.status === "preview" && (
                          <button 
                            onClick={() => handlePublishTheme(h.version)}
                            className="px-3 py-1 bg-emerald-500/10 hover:bg-emerald-500/20 text-emerald-400 border border-emerald-500/20 rounded font-semibold text-[10px]"
                          >
                            Publish Live
                          </button>
                        )}
                        {h.status === "archived" && (
                          <button 
                            onClick={() => handleRollback(h.version)}
                            className="px-3 py-1 bg-indigo-500/10 hover:bg-indigo-500/20 text-indigo-400 border border-indigo-500/20 rounded font-semibold text-[10px]"
                          >
                            Rollback here
                          </button>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* TAB 3: DOMAINS */}
          {activeTab === "domains" && (
            <div className="space-y-6">
              <h2 className="text-xl font-bold text-white mb-4">Custom Domains</h2>
              <div className="flex gap-3">
                <input 
                  type="text" 
                  placeholder="e.g. portal.oakridge.edu" 
                  value={newDomain}
                  onChange={e => setNewDomain(e.target.value)}
                  className="flex-1 bg-gray-900 border border-gray-800 rounded-xl px-4 py-2.5 text-sm text-gray-100 focus:outline-none focus:border-teal-500"
                />
                <button 
                  onClick={handleAddDomain}
                  className="px-5 py-2.5 bg-teal-500 hover:bg-teal-600 text-white font-bold rounded-xl text-sm transition-all"
                >
                  Add Domain
                </button>
              </div>

              <div className="space-y-3 mt-4">
                {domains.map(d => (
                  <div key={d.id} className="p-4 bg-gray-900/30 border border-gray-800 rounded-xl">
                    <div className="flex justify-between items-center mb-3">
                      <div>
                        <span className="font-bold text-white text-sm">{d.domain}</span>
                        {d.is_primary && (
                          <span className="ml-2.5 px-2 py-0.5 bg-teal-500/10 text-teal-400 border border-teal-500/20 text-[10px] uppercase font-bold rounded">Primary</span>
                        )}
                      </div>
                      <div className="flex gap-2">
                        {d.verification_status !== "VERIFIED" ? (
                          <button 
                            onClick={() => handleVerifyDomain(d.id)}
                            className="px-2.5 py-1 bg-amber-500/10 hover:bg-amber-500/20 text-amber-400 border border-amber-500/20 rounded text-[10px] font-bold"
                          >
                            Verify DNS
                          </button>
                        ) : (
                          !d.is_primary && (
                            <button 
                              onClick={() => handleSetPrimaryDomain(d.id)}
                              className="px-2.5 py-1 bg-gray-800 hover:bg-gray-700 text-gray-300 border border-gray-700 rounded text-[10px] font-bold"
                            >
                              Set Primary
                            </button>
                          )
                        )}
                        <button 
                          onClick={() => handleDeleteDomain(d.id)}
                          className="p-1 bg-red-500/10 hover:bg-red-500/20 text-red-400 border border-red-500/20 rounded"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    </div>
                    
                    <div className="grid grid-cols-2 gap-4 text-xs text-gray-400 pt-2 border-t border-gray-800/40">
                      <div>
                        <span className="block text-[10px] text-gray-500 uppercase font-semibold">SSL Verification Status</span>
                        <span className={`font-bold ${d.ssl_status === "ACTIVE" ? "text-emerald-400" : "text-amber-400"}`}>{d.ssl_status}</span>
                      </div>
                      <div>
                        <span className="block text-[10px] text-gray-500 uppercase font-semibold">TXT Verification Token</span>
                        <code className="text-gray-300 bg-gray-950 px-1 py-0.5 rounded text-[10px]">{d.verification_token}</code>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* TAB 4: EMAILS */}
          {activeTab === "emails" && (
            <div className="space-y-6">
              <h2 className="text-xl font-bold text-white mb-4">Branded Email Template Sandbox</h2>
              <p className="text-xs text-gray-400">Preview email wrapper layout applied dynamically using the active brand configurations.</p>
              
              <div className="border border-gray-800 rounded-xl overflow-hidden bg-white">
                <div style={{ backgroundColor: theme.primary_color }} className="p-4 text-center border-b-4 border-teal-400">
                  <span className="text-white font-bold text-lg">{brand.app_name}</span>
                </div>
                <div className="p-6 text-gray-800 min-h-[120px] text-sm">
                  <h3 style={{ color: theme.primary_color }} className="text-lg font-bold mb-2">Verification Required</h3>
                  <p>Welcome! Please verify your school onboarding request by clicking the validation link below.</p>
                  <button style={{ backgroundColor: theme.primary_color }} className="mt-4 px-4 py-2 text-white font-bold text-xs rounded shadow">
                    Verify Registration
                  </button>
                </div>
                <div className="p-4 bg-gray-50 border-t border-gray-200 text-center text-[10px] text-gray-500">
                  <p>{brand.footer_text}</p>
                </div>
              </div>
            </div>
          )}

        </div>

        {/* Dynamic Sandbox Live Preview Sidebar */}
        <div className="bg-[#111625] border border-gray-800 rounded-2xl p-6 shadow-xl shadow-black/30 h-fit">
          <h3 className="text-md font-bold text-white mb-4 flex items-center gap-2">
            <Eye className="w-5 h-5 text-teal-400" />
            Live Preview
          </h3>
          <div className="border border-gray-800 rounded-xl overflow-hidden bg-[#0B0F19] text-xs">
            {/* Nav Header mockup */}
            <div className="p-3 border-b border-gray-800 flex justify-between items-center" style={{ borderTop: `3px solid ${theme.primary_color}` }}>
              <div className="flex items-center gap-2">
                <div style={{ backgroundColor: theme.primary_color }} className="w-4 h-4 rounded-full flex items-center justify-center text-[9px] text-white font-extrabold">
                  {brand.short_name[0] || "E"}
                </div>
                <span className="font-bold text-white">{brand.app_name}</span>
              </div>
              <span className="px-2 py-0.5 rounded bg-gray-800 text-[10px] text-gray-400">v1.2.0</span>
            </div>

            {/* Dashboard Mockup */}
            <div className="p-4 space-y-3">
              <div className="flex gap-2">
                <div className="h-6 w-1/3 rounded bg-gray-800/40"></div>
                <div className="h-6 w-1/3 rounded bg-gray-800/40"></div>
              </div>
              <div className="p-3 bg-gray-900/60 rounded border border-gray-800">
                <span className="block font-semibold text-gray-300">Total Active Classes</span>
                <span style={{ color: theme.secondary_color }} className="text-lg font-bold">12 Classes</span>
              </div>
              <div className="p-3 bg-gray-900/60 rounded border border-gray-800">
                <span className="block font-semibold text-gray-300">Active Impersonations</span>
                <span style={{ color: theme.accent_color }} className="text-lg font-bold">0 Sessions</span>
              </div>
            </div>
          </div>
        </div>

      </div>
    </div>
  )
}

function Trash2(props: React.SVGProps<SVGSVGElement>) {
  return (
    <svg
      {...props}
      xmlns="http://www.w3.org/2000/svg"
      width="24"
      height="24"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d="M3 6h18" />
      <path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6" />
      <path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2" />
    </svg>
  )
}
