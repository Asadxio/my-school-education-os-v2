"use client"

import React, { useState } from "react"
import { 
  Globe, Search, Filter, ShieldAlert, Lock, Unlock, AlertTriangle, CheckCircle, 
  Trash2, FileText, ChevronRight, X, UserCheck, Wrench, Settings, Plus
} from "lucide-react"

export default function TenantManagement() {
  const [tenants, setTenants] = useState([
    { id: "1", tenant_id: "test_school_a", legal_name: "Oakridge International", domain: "oakridge.edu", status: "ACTIVE", maintenance_mode: false, is_locked: false, tags: ["Premium", "US-East"], risk_flags: [], notes: "Key regional partner." },
    { id: "2", tenant_id: "test_school_b", legal_name: "Greenwood High", domain: "greenwood.edu", status: "TRIAL", maintenance_mode: false, is_locked: false, tags: ["Trial"], risk_flags: [], notes: "Trialing since last week." },
    { id: "3", tenant_id: "test_school_c", legal_name: "St. Francis School", domain: "stfrancis.edu", status: "SUSPENDED", maintenance_mode: true, is_locked: true, tags: ["Risk-High"], risk_flags: ["LATE_PAYMENT"], notes: "Pending fee clearance." },
  ])

  const [selectedTenant, setSelectedTenant] = useState<any>(null)
  const [actionReason, setActionReason] = useState("")
  const [showConfirmModal, setShowConfirmModal] = useState(false)
  const [confirmAction, setConfirmAction] = useState<{ type: string, tenantId: string } | null>(null)

  const triggerAction = (type: string, tenantId: string) => {
    setConfirmAction({ type, tenantId })
    setActionReason("")
    setShowConfirmModal(true)
  }

  const handleConfirmAction = () => {
    if (!confirmAction) return
    const { type, tenantId } = confirmAction

    setTenants(prev => prev.map(t => {
      if (t.tenant_id === tenantId) {
        if (type === "lock") return { ...t, is_locked: true }
        if (type === "unlock") return { ...t, is_locked: false }
        if (type === "suspend") return { ...t, status: "SUSPENDED" }
        if (type === "reactivate") return { ...t, status: "ACTIVE" }
        if (type === "maintenance") return { ...t, maintenance_mode: !t.maintenance_mode }
        if (type === "soft_delete") return { ...t, status: "ARCHIVED" }
      }
      return t
    }))

    // If selected tenant, update view
    if (selectedTenant && selectedTenant.tenant_id === tenantId) {
      setSelectedTenant((prev: any) => {
        if (type === "lock") return { ...prev, is_locked: true }
        if (type === "unlock") return { ...prev, is_locked: false }
        if (type === "suspend") return { ...prev, status: "SUSPENDED" }
        if (type === "reactivate") return { ...prev, status: "ACTIVE" }
        if (type === "maintenance") return { ...prev, maintenance_mode: !prev.maintenance_mode }
        if (type === "soft_delete") return { ...prev, status: "ARCHIVED" }
        return prev
      })
    }

    setShowConfirmModal(false)
    setConfirmAction(null)
  }

  return (
    <div className="min-h-screen bg-[#0B0F19] text-gray-100 p-8 font-sans">
      <div className="flex justify-between items-center mb-8 border-b border-gray-800 pb-6">
        <div>
          <h1 className="text-3xl font-extrabold bg-clip-text text-transparent bg-gradient-to-r from-blue-400 via-indigo-400 to-purple-400">
            Tenant & School Registry
          </h1>
          <p className="text-gray-400 mt-1 text-sm">Manage school states, tags, custom features, and platform locks.</p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Registry Directory */}
        <div className="lg:col-span-2 bg-[#111625] border border-gray-800 rounded-2xl p-6 shadow-xl shadow-black/30">
          <div className="flex justify-between items-center mb-6">
            <h2 className="text-lg font-bold text-white flex items-center gap-2">
              <Globe className="w-5 h-5 text-indigo-400" />
              School Index
            </h2>
            <div className="flex gap-2">
              <input 
                type="text" 
                placeholder="Search tenant registries..." 
                className="bg-gray-900 border border-gray-800 px-3 py-1.5 rounded-lg text-xs focus:outline-none focus:border-blue-500 text-gray-200"
              />
              <button className="p-2 bg-gray-900 hover:bg-gray-800 text-gray-400 rounded-lg border border-gray-800">
                <Filter className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>

          <div className="space-y-3">
            {tenants.map(t => (
              <div 
                key={t.id} 
                onClick={() => setSelectedTenant(t)}
                className={`p-4 rounded-xl border transition-all duration-150 cursor-pointer flex justify-between items-center ${
                  selectedTenant?.tenant_id === t.tenant_id 
                    ? 'bg-blue-500/10 border-blue-500/30' 
                    : 'bg-gray-900/40 border-gray-800/80 hover:bg-gray-900/60'
                }`}
              >
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-bold text-white text-sm">{t.legal_name}</span>
                    <span className="font-mono text-[10px] text-gray-400 bg-gray-800 px-1.5 py-0.5 rounded border border-gray-700">{t.tenant_id}</span>
                  </div>
                  <div className="flex items-center gap-4 mt-1.5 text-xs text-gray-400">
                    <span>{t.domain}</span>
                    <span>•</span>
                    <span className={`font-semibold ${
                      t.status === 'ACTIVE' ? 'text-emerald-400' :
                      t.status === 'TRIAL' ? 'text-blue-400' : 'text-rose-400'
                    }`}>{t.status}</span>
                    {t.maintenance_mode && (
                      <>
                        <span>•</span>
                        <span className="text-amber-400 font-semibold flex items-center gap-1">
                          <Wrench className="w-3 h-3" /> Maintenance
                        </span>
                      </>
                    )}
                    {t.is_locked && (
                      <>
                        <span>•</span>
                        <span className="text-rose-400 font-semibold flex items-center gap-1">
                          <Lock className="w-3 h-3" /> Locked
                        </span>
                      </>
                    )}
                  </div>
                </div>
                <ChevronRight className="w-4 h-4 text-gray-500" />
              </div>
            ))}
          </div>
        </div>

        {/* Selected Profile Inspector Panel */}
        <div className="bg-[#111625] border border-gray-800 rounded-2xl p-6 shadow-xl shadow-black/30">
          {selectedTenant ? (
            <div className="space-y-6">
              <div className="border-b border-gray-800 pb-4">
                <h2 className="text-lg font-bold text-white">{selectedTenant.legal_name}</h2>
                <p className="text-gray-400 text-xs mt-0.5 font-mono">{selectedTenant.tenant_id}</p>
              </div>

              {/* Status Section */}
              <div className="space-y-3">
                <h3 className="text-xs font-semibold uppercase tracking-wider text-gray-400">Operational Actions</h3>
                <div className="grid grid-cols-2 gap-2">
                  {selectedTenant.is_locked ? (
                    <button 
                      onClick={() => triggerAction("unlock", selectedTenant.tenant_id)}
                      className="flex items-center justify-center gap-1.5 py-2 bg-emerald-500/10 hover:bg-emerald-500/20 text-emerald-400 rounded-lg border border-emerald-500/20 text-xs font-bold transition-all duration-150"
                    >
                      <Unlock className="w-3.5 h-3.5" /> Unlock Tenant
                    </button>
                  ) : (
                    <button 
                      onClick={() => triggerAction("lock", selectedTenant.tenant_id)}
                      className="flex items-center justify-center gap-1.5 py-2 bg-amber-500/10 hover:bg-amber-500/20 text-amber-400 rounded-lg border border-amber-500/20 text-xs font-bold transition-all duration-150"
                    >
                      <Lock className="w-3.5 h-3.5" /> Lock Tenant
                    </button>
                  )}

                  <button 
                    onClick={() => triggerAction("maintenance", selectedTenant.tenant_id)}
                    className="flex items-center justify-center gap-1.5 py-2 bg-indigo-500/10 hover:bg-indigo-500/20 text-indigo-400 rounded-lg border border-indigo-500/20 text-xs font-bold transition-all duration-150"
                  >
                    <Wrench className="w-3.5 h-3.5" /> Toggle Main.
                  </button>
                </div>

                <div className="grid grid-cols-2 gap-2">
                  {selectedTenant.status === "SUSPENDED" ? (
                    <button 
                      onClick={() => triggerAction("reactivate", selectedTenant.tenant_id)}
                      className="flex items-center justify-center gap-1.5 py-2 bg-emerald-500/10 hover:bg-emerald-500/20 text-emerald-400 rounded-lg border border-emerald-500/20 text-xs font-bold transition-all duration-150"
                    >
                      Reactivate
                    </button>
                  ) : (
                    <button 
                      onClick={() => triggerAction("suspend", selectedTenant.tenant_id)}
                      className="flex items-center justify-center gap-1.5 py-2 bg-rose-500/10 hover:bg-rose-500/20 text-rose-400 rounded-lg border border-rose-500/20 text-xs font-bold transition-all duration-150"
                    >
                      Suspend
                    </button>
                  )}

                  <button 
                    onClick={() => triggerAction("soft_delete", selectedTenant.tenant_id)}
                    className="flex items-center justify-center gap-1.5 py-2 bg-gray-800 hover:bg-gray-700 text-gray-300 rounded-lg border border-gray-700 text-xs font-bold transition-all duration-150"
                  >
                    <Trash2 className="w-3.5 h-3.5" /> Archive
                  </button>
                </div>
              </div>

              {/* Internal Notes */}
              <div className="space-y-2">
                <h3 className="text-xs font-semibold uppercase tracking-wider text-gray-400">Internal Audit Notes</h3>
                <textarea 
                  value={selectedTenant.notes}
                  onChange={(e) => setSelectedTenant({ ...selectedTenant, notes: e.target.value })}
                  className="w-full bg-gray-900 border border-gray-800 rounded-lg p-2 text-xs text-gray-200 h-20 resize-none focus:outline-none focus:border-blue-500"
                />
              </div>

              {/* Tags & Flags */}
              <div className="space-y-2">
                <h3 className="text-xs font-semibold uppercase tracking-wider text-gray-400">Tags & Metadata</h3>
                <div className="flex flex-wrap gap-1">
                  {selectedTenant.tags.map((tag: string) => (
                    <span key={tag} className="px-2 py-0.5 bg-gray-800 text-gray-400 rounded text-[10px] border border-gray-700">{tag}</span>
                  ))}
                  <button className="px-2 py-0.5 bg-blue-500/10 text-blue-400 border border-blue-500/20 rounded text-[10px] font-bold hover:bg-blue-500/20 transition-all duration-150">
                    + Add Tag
                  </button>
                </div>
              </div>
            </div>
          ) : (
            <div className="h-full flex flex-col justify-center items-center text-center text-gray-500 py-16">
              <Settings className="w-12 h-12 mb-3 text-gray-700 animate-spin" style={{ animationDuration: '6s' }} />
              <p className="text-sm">Select a tenant from the index registry directory to inspect and execute administrative tasks.</p>
            </div>
          )}
        </div>
      </div>

      {/* Standardized destructive action confirm modal */}
      {showConfirmModal && confirmAction && (
        <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm flex justify-center items-center p-4">
          <div className="bg-[#111625] border border-gray-800 rounded-2xl max-w-md w-full p-6 shadow-2xl shadow-black relative">
            <h2 className="text-lg font-bold text-white flex items-center gap-2">
              <ShieldAlert className="w-5 h-5 text-amber-500" />
              Standardized Audit Confirmation Required
            </h2>
            <p className="text-xs text-gray-400 mt-2">
              You are about to execute a privileged operation: <span className="font-bold text-gray-200 uppercase">{confirmAction.type}</span> on tenant <span className="font-mono text-gray-200">{confirmAction.tenantId}</span>.
            </p>

            <div className="mt-4 space-y-3">
              <div>
                <label className="block text-xs font-semibold text-gray-400 mb-1">Reason for Action</label>
                <input 
                  type="text" 
                  required
                  placeholder="Mandatory reason for audit logs..." 
                  value={actionReason}
                  onChange={(e) => setActionReason(e.target.value)}
                  className="w-full bg-gray-900 border border-gray-800 rounded-lg p-2.5 text-xs text-gray-200 focus:outline-none focus:border-blue-500"
                />
              </div>
            </div>

            <div className="mt-6 flex justify-end gap-2">
              <button 
                onClick={() => setShowConfirmModal(false)}
                className="px-4 py-2 bg-gray-800 hover:bg-gray-700 text-gray-300 rounded-lg border border-gray-700 text-xs font-bold transition-all duration-150"
              >
                Cancel
              </button>
              <button 
                onClick={handleConfirmAction}
                disabled={!actionReason.trim()}
                className="px-4 py-2 bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 text-white rounded-lg text-xs font-bold transition-all duration-150 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                Confirm Privileged Action
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
