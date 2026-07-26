"use client"

import React, { useState } from "react"
import { 
  Eye, Shield, ShieldAlert, LogOut, RefreshCw, Key, ShieldCheck, Play, StopCircle, 
  Terminal, Globe, AlertTriangle
} from "lucide-react"

export default function ImpersonationConsole() {
  const [activeSessions, setActiveSessions] = useState([
    { id: "1", target_tenant_id: "test_school_a", reason: "Debugging invoicing issue", ip_address: "192.168.1.1", user_agent: "Chrome 124.0", expires_at: "2026-07-26T23:30:00Z" }
  ])

  const [targetTenantId, setTargetTenantId] = useState("")
  const [reason, setReason] = useState("")
  const [duration, setDuration] = useState(60)
  const [readOnly, setReadOnly] = useState(true)
  const [loading, setLoading] = useState(false)

  const handleStartImpersonation = (e: React.FormEvent) => {
    e.preventDefault()
    if (!targetTenantId || !reason) return

    setLoading(true)
    setTimeout(() => {
      const now = new Date()
      const expiry = new Date(now.getTime() + duration * 60000)
      
      const newSession = {
        id: Math.random().toString(),
        target_tenant_id: targetTenantId,
        reason: reason,
        ip_address: "127.0.0.1",
        user_agent: navigator.userAgent,
        expires_at: expiry.toISOString()
      }
      
      setActiveSessions([newSession]) // Enforce one active session per administrator
      setTargetTenantId("")
      setReason("")
      setLoading(false)
    }, 800)
  }

  const handleRevokeSession = (sessionId: string) => {
    setActiveSessions(prev => prev.filter(s => s.id !== sessionId))
  }

  const handleRevokeAll = () => {
    setActiveSessions([])
  }

  return (
    <div className="min-h-screen bg-[#0B0F19] text-gray-100 p-8 font-sans">
      <div className="flex justify-between items-center mb-8 border-b border-gray-800 pb-6">
        <div>
          <h1 className="text-3xl font-extrabold bg-clip-text text-transparent bg-gradient-to-r from-blue-400 via-indigo-400 to-purple-400">
            Impersonation Command Center
          </h1>
          <p className="text-gray-400 mt-1 text-sm">Issue short-lived access credentials to target school environments for troubleshooting support.</p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Session Creator */}
        <div className="lg:col-span-2 bg-[#111625] border border-gray-800 rounded-2xl p-6 shadow-xl shadow-black/30">
          <h2 className="text-lg font-bold text-white mb-6 flex items-center gap-2">
            <Key className="w-5 h-5 text-blue-400" />
            Configure Access Token
          </h2>

          <form onSubmit={handleStartImpersonation} className="space-y-6">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div>
                <label className="block text-xs font-semibold text-gray-400 mb-2">Target Tenant Identifier (School ID)</label>
                <input 
                  type="text" 
                  required
                  placeholder="e.g. test_school_a" 
                  value={targetTenantId}
                  onChange={(e) => setTargetTenantId(e.target.value)}
                  className="w-full bg-gray-900 border border-gray-800 rounded-lg p-3 text-xs text-gray-200 focus:outline-none focus:border-blue-500"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-gray-400 mb-2">Session Expiry (Minutes)</label>
                <select 
                  value={duration} 
                  onChange={(e) => setDuration(Number(e.target.value))}
                  className="w-full bg-gray-900 border border-gray-800 rounded-lg p-3 text-xs text-gray-200 focus:outline-none focus:border-blue-500"
                >
                  <option value={15}>15 minutes (Idle timeout guard)</option>
                  <option value={30}>30 minutes</option>
                  <option value={60}>1 hour</option>
                  <option value={120}>2 hours</option>
                </select>
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-gray-400 mb-2">Justification for Access (Audit Reason)</label>
              <textarea 
                required
                placeholder="Must provide detailed justification. This action is permanently audited..." 
                value={reason}
                onChange={(e) => setReason(e.target.value)}
                className="w-full bg-gray-900 border border-gray-800 rounded-lg p-3 text-xs text-gray-200 h-24 resize-none focus:outline-none focus:border-blue-500"
              />
            </div>

            <div className="flex items-center gap-3 p-4 bg-gray-900/60 rounded-xl border border-gray-800">
              <input 
                type="checkbox" 
                id="readonly" 
                checked={readOnly}
                onChange={(e) => setReadOnly(e.target.checked)}
                className="rounded border-gray-800 bg-gray-900 text-blue-500 focus:ring-blue-500 w-4 h-4"
              />
              <div>
                <label htmlFor="readonly" className="block text-xs font-bold text-gray-200">Enforce Read-Only Access Mode</label>
                <span className="text-[10px] text-gray-400">Strictly blocks all write/delete endpoints during this session. Recommended for support queries.</span>
              </div>
            </div>

            <button 
              type="submit"
              disabled={loading}
              className="w-full py-3 bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 text-white text-xs font-bold rounded-lg shadow-lg shadow-indigo-500/20 transition-all duration-200 flex justify-center items-center gap-2"
            >
              {loading ? (
                <RefreshCw className="w-4 h-4 animate-spin" />
              ) : (
                <>
                  <Play className="w-4 h-4 fill-current" />
                  Generate Administrative Impersonation Token
                </>
              )}
            </button>
          </form>
        </div>

        {/* Active Impersonations Panel */}
        <div className="bg-[#111625] border border-gray-800 rounded-2xl p-6 shadow-xl shadow-black/30 flex flex-col justify-between">
          <div>
            <div className="flex justify-between items-center mb-6">
              <h2 className="text-lg font-bold text-white flex items-center gap-2">
                <ShieldCheck className="w-5 h-5 text-emerald-400" />
                Active Sessions
              </h2>
              {activeSessions.length > 0 && (
                <button 
                  onClick={handleRevokeAll}
                  className="text-[10px] font-bold text-rose-400 hover:text-rose-300 transition-colors duration-150 uppercase"
                >
                  Revoke All
                </button>
              )}
            </div>

            <div className="space-y-4">
              {activeSessions.map(sess => (
                <div key={sess.id} className="p-4 bg-gray-900/60 rounded-xl border border-gray-800/80 space-y-3 relative overflow-hidden">
                  <div className="absolute top-0 left-0 bottom-0 w-1 bg-emerald-500"></div>
                  <div className="flex justify-between items-start pl-2">
                    <div>
                      <span className="text-[10px] uppercase font-bold text-gray-400 tracking-wider">Impersonating</span>
                      <h4 className="text-sm font-bold text-white font-mono">{sess.target_tenant_id}</h4>
                    </div>
                    <button 
                      onClick={() => handleRevokeSession(sess.id)}
                      className="p-1.5 bg-rose-500/10 hover:bg-rose-500/20 text-rose-400 rounded-lg border border-rose-500/20 transition-all duration-150"
                    >
                      <LogOut className="w-3.5 h-3.5" />
                    </button>
                  </div>
                  <div className="pl-2 space-y-1 text-[11px] text-gray-400">
                    <p><span className="font-semibold text-gray-300">Reason:</span> {sess.reason}</p>
                    <p><span className="font-semibold text-gray-300">IP:</span> {sess.ip_address}</p>
                    <p><span className="font-semibold text-gray-300">Expires:</span> {new Date(sess.expires_at).toLocaleTimeString()}</p>
                  </div>
                </div>
              ))}

              {activeSessions.length === 0 && (
                <div className="text-center py-16 text-gray-500 flex flex-col justify-center items-center">
                  <Terminal className="w-12 h-12 mb-3 text-gray-800" />
                  <p className="text-xs">No active impersonation sessions. All systems secure.</p>
                </div>
              )}
            </div>
          </div>

          {activeSessions.length > 0 && (
            <div className="mt-8 p-4 bg-amber-500/10 rounded-xl border border-amber-500/20 flex gap-3">
              <AlertTriangle className="w-5 h-5 text-amber-500 shrink-0" />
              <div className="text-[10px] text-amber-400 leading-normal">
                <span className="font-bold">Security Advisory:</span> Active sessions grant elevated privileges. Revoke sessions immediately when your support check is complete.
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
