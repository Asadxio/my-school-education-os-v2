"use client"

import React, { useState, useEffect } from "react"
import { 
  Shield, Users, Activity, CreditCard, Lock, Eye, AlertTriangle, CheckCircle, 
  RefreshCw, Server, Send, Search, Filter, Ban, Wrench, Globe, RefreshCcw, Bell
} from "lucide-react"

export default function SuperAdminDashboard() {
  const [metrics, setMetrics] = useState({
    mrr: 12450.0,
    arr: 149400.0,
    locked_tenants: 2,
    maintenance_tenants: 1,
    active_impersonations: 1,
    queue_health: "HEALTHY",
    broadcast_failures: 0,
    api_latency_ms: 12.5,
    error_rate_pct: 0.05
  })
  
  const [tenants, setTenants] = useState([
    { id: "1", tenant_id: "test_school_a", legal_name: "Oakridge International", status: "ACTIVE", maintenance_mode: false, is_locked: false, tags: ["Premium", "US-East"], risk_flags: [] },
    { id: "2", tenant_id: "test_school_b", legal_name: "Greenwood High", status: "TRIAL", maintenance_mode: false, is_locked: false, tags: ["Trial"], risk_flags: [] },
    { id: "3", tenant_id: "test_school_c", legal_name: "St. Francis School", status: "SUSPENDED", maintenance_mode: true, is_locked: true, tags: ["Risk-High"], risk_flags: ["LATE_PAYMENT"] },
  ])

  const [loading, setLoading] = useState(false)
  const [activeTab, setActiveTab] = useState("dashboard")

  const refreshData = () => {
    setLoading(true)
    setTimeout(() => {
      setLoading(false)
    }, 800)
  }

  return (
    <div className="min-h-screen bg-[#0B0F19] text-gray-100 font-sans p-8">
      {/* Top Header */}
      <div className="flex justify-between items-center mb-8 border-b border-gray-800 pb-6">
        <div>
          <div className="flex items-center gap-2">
            <Shield className="w-8 h-8 text-blue-500 animate-pulse" />
            <h1 className="text-3xl font-extrabold tracking-tight bg-clip-text text-transparent bg-gradient-to-r from-blue-400 via-indigo-400 to-purple-400">
              Education OS — Super Admin SaaS Hub
            </h1>
          </div>
          <p className="text-gray-400 mt-1 text-sm">Monitor platform health, multi-tenant subscription lifecycles, and security operations.</p>
        </div>
        <button 
          onClick={refreshData}
          className="flex items-center gap-2 px-4 py-2 bg-gray-800 hover:bg-gray-700 text-white rounded-lg transition-all duration-200 border border-gray-700"
        >
          <RefreshCcw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          {loading ? 'Refreshing...' : 'Refresh Hub'}
        </button>
      </div>

      {/* Grid Stats */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
        {/* MRR / ARR */}
        <div className="bg-gradient-to-br from-[#161D30] to-[#111625] p-6 rounded-2xl border border-gray-800 relative overflow-hidden shadow-lg shadow-black/40">
          <div className="flex justify-between items-start">
            <div>
              <p className="text-gray-400 text-xs font-semibold uppercase tracking-wider">Recurring Revenue</p>
              <h3 className="text-2xl font-bold mt-2 text-white">${metrics.mrr.toLocaleString()}/mo</h3>
              <p className="text-emerald-500 text-xs mt-1 font-medium">ARR: ${metrics.arr.toLocaleString()}/yr</p>
            </div>
            <div className="p-3 bg-blue-500/10 rounded-xl border border-blue-500/20 text-blue-400">
              <CreditCard className="w-5 h-5" />
            </div>
          </div>
          <div className="absolute bottom-0 left-0 right-0 h-1 bg-gradient-to-r from-blue-500 to-indigo-500"></div>
        </div>

        {/* Tenant Status Flags */}
        <div className="bg-gradient-to-br from-[#161D30] to-[#111625] p-6 rounded-2xl border border-gray-800 relative overflow-hidden shadow-lg shadow-black/40">
          <div className="flex justify-between items-start">
            <div>
              <p className="text-gray-400 text-xs font-semibold uppercase tracking-wider">Tenant Health Anomalies</p>
              <h3 className="text-2xl font-bold mt-2 text-white">{metrics.locked_tenants} Locked</h3>
              <p className="text-amber-500 text-xs mt-1 font-medium">{metrics.maintenance_tenants} in Maintenance</p>
            </div>
            <div className="p-3 bg-amber-500/10 rounded-xl border border-amber-500/20 text-amber-400">
              <Lock className="w-5 h-5" />
            </div>
          </div>
          <div className="absolute bottom-0 left-0 right-0 h-1 bg-gradient-to-r from-amber-500 to-orange-500"></div>
        </div>

        {/* Active Impersonations */}
        <div className="bg-gradient-to-br from-[#161D30] to-[#111625] p-6 rounded-2xl border border-gray-800 relative overflow-hidden shadow-lg shadow-black/40">
          <div className="flex justify-between items-start">
            <div>
              <p className="text-gray-400 text-xs font-semibold uppercase tracking-wider">Active Impersonations</p>
              <h3 className="text-2xl font-bold mt-2 text-white">{metrics.active_impersonations} Sessions</h3>
              <p className="text-gray-400 text-xs mt-1">Configurable timeout active</p>
            </div>
            <div className="p-3 bg-purple-500/10 rounded-xl border border-purple-500/20 text-purple-400">
              <Eye className="w-5 h-5" />
            </div>
          </div>
          <div className="absolute bottom-0 left-0 right-0 h-1 bg-gradient-to-r from-purple-500 to-pink-500"></div>
        </div>

        {/* Core Latency / Engine Health */}
        <div className="bg-gradient-to-br from-[#161D30] to-[#111625] p-6 rounded-2xl border border-gray-800 relative overflow-hidden shadow-lg shadow-black/40">
          <div className="flex justify-between items-start">
            <div>
              <p className="text-gray-400 text-xs font-semibold uppercase tracking-wider">Platform Health status</p>
              <h3 className="text-2xl font-bold mt-2 text-emerald-400">{metrics.queue_health}</h3>
              <p className="text-gray-400 text-xs mt-1">Avg Latency: {metrics.api_latency_ms}ms</p>
            </div>
            <div className="p-3 bg-emerald-500/10 rounded-xl border border-emerald-500/20 text-emerald-400">
              <Activity className="w-5 h-5" />
            </div>
          </div>
          <div className="absolute bottom-0 left-0 right-0 h-1 bg-gradient-to-r from-emerald-500 to-teal-500"></div>
        </div>
      </div>

      {/* Main Panel Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Left column: Tenant List */}
        <div className="lg:col-span-2 bg-[#111625] border border-gray-800 rounded-2xl p-6 shadow-xl shadow-black/30">
          <div className="flex justify-between items-center mb-6">
            <h2 className="text-xl font-bold text-white flex items-center gap-2">
              <Globe className="w-5 h-5 text-indigo-400" />
              Tenant Registry Management
            </h2>
            <div className="flex gap-2">
              <input 
                type="text" 
                placeholder="Search schools..." 
                className="bg-gray-900 border border-gray-800 px-3 py-1.5 rounded-lg text-xs focus:outline-none focus:border-blue-500 text-gray-200"
              />
              <button className="p-2 bg-gray-900 hover:bg-gray-800 text-gray-400 rounded-lg border border-gray-800">
                <Filter className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="border-b border-gray-800 text-gray-400 uppercase tracking-wider">
                  <th className="pb-3 font-semibold">Tenant ID</th>
                  <th className="pb-3 font-semibold">School Name</th>
                  <th className="pb-3 font-semibold">Status</th>
                  <th className="pb-3 font-semibold">Tags</th>
                  <th className="pb-3 font-semibold">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-800">
                {tenants.map(t => (
                  <tr key={t.id} className="hover:bg-gray-900/40 transition-colors duration-150">
                    <td className="py-4 font-mono font-bold text-gray-300">{t.tenant_id}</td>
                    <td className="py-4 font-medium text-white">{t.legal_name}</td>
                    <td className="py-4">
                      <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                        t.status === 'ACTIVE' ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20' :
                        t.status === 'TRIAL' ? 'bg-blue-500/10 text-blue-400 border border-blue-500/20' :
                        'bg-rose-500/10 text-rose-400 border border-rose-500/20'
                      }`}>
                        {t.status}
                      </span>
                    </td>
                    <td className="py-4">
                      <div className="flex gap-1">
                        {t.tags.map(tag => (
                          <span key={tag} className="px-1.5 py-0.5 bg-gray-800 text-gray-400 rounded text-[9px] border border-gray-700">{tag}</span>
                        ))}
                      </div>
                    </td>
                    <td className="py-4">
                      <div className="flex gap-2">
                        <button className="px-2 py-1 bg-gray-800 hover:bg-gray-700 text-gray-300 rounded border border-gray-700 font-semibold transition-all duration-150">
                          Lock
                        </button>
                        <button className="px-2 py-1 bg-indigo-500/10 hover:bg-indigo-500/20 text-indigo-400 rounded border border-indigo-500/20 font-semibold transition-all duration-150">
                          Impersonate
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Right column: Queue health, logs, broadcasts */}
        <div className="space-y-8">
          {/* Queue & Worker Health Dashboard */}
          <div className="bg-[#111625] border border-gray-800 rounded-2xl p-6 shadow-xl shadow-black/30">
            <h2 className="text-lg font-bold text-white mb-4 flex items-center gap-2">
              <Server className="w-5 h-5 text-emerald-400" />
              Event Queue & Worker Health
            </h2>
            <div className="space-y-4">
              <div className="flex justify-between items-center p-3 bg-gray-900/60 rounded-xl border border-gray-800">
                <span className="text-xs text-gray-400">Redis Broker Connected</span>
                <span className="flex items-center gap-1.5 text-xs text-emerald-400 font-semibold">
                  <span className="w-2.5 h-2.5 bg-emerald-500 rounded-full animate-ping"></span>
                  Active
                </span>
              </div>
              <div className="flex justify-between items-center p-3 bg-gray-900/60 rounded-xl border border-gray-800">
                <span className="text-xs text-gray-400">Retry Worker Status</span>
                <span className="text-xs text-emerald-400 font-semibold">Idle</span>
              </div>
              <div className="flex justify-between items-center p-3 bg-gray-900/60 rounded-xl border border-gray-800">
                <span className="text-xs text-gray-400">Broadcast Failures</span>
                <span className="text-xs text-rose-400 font-semibold">{metrics.broadcast_failures}</span>
              </div>
            </div>
          </div>

          {/* Platform Announcements and Broadcast center */}
          <div className="bg-[#111625] border border-gray-800 rounded-2xl p-6 shadow-xl shadow-black/30">
            <h2 className="text-lg font-bold text-white mb-4 flex items-center gap-2">
              <Bell className="w-5 h-5 text-blue-400" />
              Broadcast Center
            </h2>
            <form className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-gray-400 mb-1.5">Broadcast Title</label>
                <input 
                  type="text" 
                  placeholder="e.g. Scheduled Maintenance Window" 
                  className="w-full bg-gray-900 border border-gray-800 rounded-lg p-2.5 text-xs text-gray-200 focus:outline-none focus:border-blue-500"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-gray-400 mb-1.5">Message Body</label>
                <textarea 
                  placeholder="Draft your platform notification message..." 
                  className="w-full bg-gray-900 border border-gray-800 rounded-lg p-2.5 text-xs text-gray-200 h-20 resize-none focus:outline-none focus:border-blue-500"
                />
              </div>
              <button 
                type="submit"
                className="w-full py-2 px-4 bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 text-white text-xs font-bold rounded-lg shadow-lg shadow-indigo-500/20 transition-all duration-200 flex justify-center items-center gap-2"
              >
                <Send className="w-3.5 h-3.5" />
                Schedule Broadcast Notification
              </button>
            </form>
          </div>
        </div>
      </div>
    </div>
  )
}
