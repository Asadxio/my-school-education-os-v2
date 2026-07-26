"use client"

import * as React from "react"
import { BarChart3, Users, AlertOctagon, TrendingUp, ShieldAlert, Tag, Gift, DollarSign, RefreshCw } from "lucide-react"

export default function SuperAdminBillingPage() {
  const [metrics, setMetrics] = React.useState<any>(null)
  const [loading, setLoading] = React.useState(true)
  const [errorMsg, setErrorMsg] = React.useState<string | null>(null)
  const [successMsg, setSuccessMsg] = React.useState<string | null>(null)

  // Coupon state
  const [couponCode, setCouponCode] = React.useState("")
  const [discountType, setDiscountType] = React.useState("percentage")
  const [discountValue, setDiscountValue] = React.useState(10)

  // Custom Plan state
  const [tenantId, setTenantId] = React.useState("")
  const [customPlanName, setCustomPlanName] = React.useState("Custom Pro Plan")
  const [customPlanCode, setCustomPlanCode] = React.useState("CUSTOM_PLAN")
  const [customPrice, setCustomPrice] = React.useState(299)
  const [maxStudents, setMaxStudents] = React.useState(5000)
  const [maxTeachers, setMaxTeachers] = React.useState(500)
  const [maxStorage, setMaxStorage] = React.useState(500)

  // Refund state
  const [refundInvoiceId, setRefundInvoiceId] = React.useState("")
  const [refundAmount, setRefundAmount] = React.useState(0)
  const [refundProvider, setRefundProvider] = React.useState("stripe")
  const [refundPaymentId, setRefundPaymentId] = React.useState("")

  React.useEffect(() => {
    fetchMetrics()
  }, [])

  const fetchMetrics = async () => {
    setLoading(true)
    setErrorMsg(null)
    try {
      const res = await fetch("/api/v1/billing/admin/dashboard")
      if (res.ok) {
        const data = await res.json()
        setMetrics(data)
      } else {
        setErrorMsg("Failed to load SaaS admin stats.")
      }
    } catch {
      setErrorMsg("Failed to connect to admin API.")
    } finally {
      setLoading(false)
    }
  }

  const handleCreateCoupon = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    setErrorMsg(null)
    setSuccessMsg(null)
    try {
      const res = await fetch("/api/v1/billing/admin/coupon", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          code: couponCode,
          discount_type: discountType,
          discount_value: discountValue,
          currency: "USD"
        })
      })
      const data = await res.json()
      if (res.ok) {
        setSuccessMsg(`Coupon code '${couponCode}' successfully created!`)
        setCouponCode("")
      } else {
        setErrorMsg(data.detail || "Coupon creation failed.")
      }
    } catch {
      setErrorMsg("Network error.")
    } finally {
      setLoading(false)
    }
  }

  const handleCreateCustomPlan = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    setErrorMsg(null)
    setSuccessMsg(null)
    try {
      const res = await fetch("/api/v1/billing/admin/custom-plan", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          tenant_id: tenantId,
          name: customPlanName,
          code: customPlanCode,
          price: customPrice,
          max_students: maxStudents,
          max_teachers: maxTeachers,
          max_storage_gb: maxStorage
        })
      })
      const data = await res.json()
      if (res.ok) {
        setSuccessMsg(`Custom plan for tenant '${tenantId}' provisioned successfully!`)
        setTenantId("")
      } else {
        setErrorMsg(data.detail || "Custom plan configuration failed.")
      }
    } catch {
      setErrorMsg("Network error.")
    } finally {
      setLoading(false)
    }
  }

  const handleTriggerRefund = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    setErrorMsg(null)
    setSuccessMsg(null)
    try {
      const res = await fetch("/api/v1/billing/admin/refund", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          invoice_id: refundInvoiceId,
          amount: refundAmount,
          payment_provider: refundProvider,
          provider_payment_id: refundPaymentId
        })
      })
      const data = await res.json()
      if (res.ok) {
        setSuccessMsg(`Refund successfully triggered! Refund ID: ${data.provider_refund_id}`)
        setRefundInvoiceId("")
        setRefundAmount(0)
        setRefundPaymentId("")
        await fetchMetrics()
      } else {
        setErrorMsg(data.detail || "Refund initiation failed.")
      }
    } catch {
      setErrorMsg("Network error.")
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="flex-1 min-h-screen bg-slate-950 p-8 text-slate-100">
      <div className="max-w-6xl mx-auto space-y-8">
        
        {/* Header */}
        <div>
          <h1 className="text-3xl font-extrabold text-white tracking-tight flex items-center">
            <ShieldAlert className="h-8 w-8 mr-3 text-indigo-400" />
            Super Admin SaaS Billing & Operations
          </h1>
          <p className="text-slate-400 mt-2">Global SaaS metrics monitoring, custom provisioning, discounts, and refund center.</p>
        </div>

        {errorMsg && (
          <div className="p-4 bg-red-900/30 border border-red-500/50 rounded-lg text-red-200 text-sm">
            {errorMsg}
          </div>
        )}

        {successMsg && (
          <div className="p-4 bg-emerald-900/30 border border-emerald-500/50 rounded-lg text-emerald-200 text-sm">
            {successMsg}
          </div>
        )}

        {loading && !metrics ? (
          <div className="flex justify-center items-center py-20">
            <RefreshCw className="h-10 w-10 text-indigo-400 animate-spin mr-3" />
            <span className="text-slate-300 font-semibold">Loading Admin Dashboard...</span>
          </div>
        ) : (
          <div className="space-y-8">

            {/* Metrics KPI dashboard */}
            <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
              <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-xl flex items-center space-x-4">
                <div className="p-3 bg-indigo-500/10 rounded-lg">
                  <TrendingUp className="h-6 w-6 text-indigo-400" />
                </div>
                <div>
                  <span className="text-xs text-slate-400 font-bold uppercase tracking-wider">MRR</span>
                  <div className="text-xl font-extrabold text-white">${metrics?.mrr.toFixed(2)}</div>
                </div>
              </div>

              <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-xl flex items-center space-x-4">
                <div className="p-3 bg-emerald-500/10 rounded-lg">
                  <DollarSign className="h-6 w-6 text-emerald-400" />
                </div>
                <div>
                  <span className="text-xs text-slate-400 font-bold uppercase tracking-wider">ARR</span>
                  <div className="text-xl font-extrabold text-white">${metrics?.arr.toFixed(2)}</div>
                </div>
              </div>

              <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-xl flex items-center space-x-4">
                <div className="p-3 bg-purple-500/10 rounded-lg">
                  <Users className="h-6 w-6 text-purple-400" />
                </div>
                <div>
                  <span className="text-xs text-slate-400 font-bold uppercase tracking-wider">Active Trials</span>
                  <div className="text-xl font-extrabold text-white">{metrics?.active_trials} Institutions</div>
                </div>
              </div>

              <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-xl flex items-center space-x-4">
                <div className="p-3 bg-red-500/10 rounded-lg">
                  <AlertOctagon className="h-6 w-6 text-red-400" />
                </div>
                <div>
                  <span className="text-xs text-slate-400 font-bold uppercase tracking-wider">Failed Invoices</span>
                  <div className="text-xl font-extrabold text-white">{metrics?.failed_payments} Unpaid</div>
                </div>
              </div>
            </div>

            {/* Custom Configuration Section */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">

              {/* Custom Plan Builder */}
              <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-xl space-y-4">
                <h3 className="text-lg font-bold text-white flex items-center">
                  <Gift className="h-5 w-5 mr-2 text-indigo-400" />
                  Provision Custom Plan
                </h3>
                <form onSubmit={handleCreateCustomPlan} className="space-y-3 text-xs">
                  <div>
                    <label className="text-slate-400 block mb-1">Target Tenant ID</label>
                    <input required type="text" value={tenantId} onChange={(e) => setTenantId(e.target.value)} className="w-full bg-slate-950 border border-slate-800 rounded p-2 text-slate-100" />
                  </div>
                  <div>
                    <label className="text-slate-400 block mb-1">Plan Name</label>
                    <input required type="text" value={customPlanName} onChange={(e) => setCustomPlanName(e.target.value)} className="w-full bg-slate-950 border border-slate-800 rounded p-2 text-slate-100" />
                  </div>
                  <div className="grid grid-cols-2 gap-2">
                    <div>
                      <label className="text-slate-400 block mb-1">Max Students</label>
                      <input required type="number" value={maxStudents} onChange={(e) => setMaxStudents(parseInt(e.target.value))} className="w-full bg-slate-950 border border-slate-800 rounded p-2 text-slate-100" />
                    </div>
                    <div>
                      <label className="text-slate-400 block mb-1">Max Teachers</label>
                      <input required type="number" value={maxTeachers} onChange={(e) => setMaxTeachers(parseInt(e.target.value))} className="w-full bg-slate-950 border border-slate-800 rounded p-2 text-slate-100" />
                    </div>
                  </div>
                  <div className="grid grid-cols-2 gap-2">
                    <div>
                      <label className="text-slate-400 block mb-1">Max Storage (GB)</label>
                      <input required type="number" value={maxStorage} onChange={(e) => setMaxStorage(parseInt(e.target.value))} className="w-full bg-slate-950 border border-slate-800 rounded p-2 text-slate-100" />
                    </div>
                    <div>
                      <label className="text-slate-400 block mb-1">Monthly Price ($)</label>
                      <input required type="number" value={customPrice} onChange={(e) => setCustomPrice(parseFloat(e.target.value))} className="w-full bg-slate-950 border border-slate-800 rounded p-2 text-slate-100" />
                    </div>
                  </div>
                  <button type="submit" className="w-full bg-indigo-600 hover:bg-indigo-700 text-white font-bold py-2 rounded text-xs transition mt-2">
                    Create Custom Plan
                  </button>
                </form>
              </div>

              {/* Coupon Generator */}
              <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-xl space-y-4">
                <h3 className="text-lg font-bold text-white flex items-center">
                  <Tag className="h-5 w-5 mr-2 text-indigo-400" />
                  Generate Coupon
                </h3>
                <form onSubmit={handleCreateCoupon} className="space-y-4 text-xs">
                  <div>
                    <label className="text-slate-400 block mb-1">Promo Code (uppercase)</label>
                    <input required type="text" placeholder="e.g. SCHOOLNEW" value={couponCode} onChange={(e) => setCouponCode(e.target.value.toUpperCase())} className="w-full bg-slate-950 border border-slate-800 rounded p-2 text-slate-100" />
                  </div>
                  <div>
                    <label className="text-slate-400 block mb-1">Discount Type</label>
                    <select value={discountType} onChange={(e) => setDiscountType(e.target.value)} className="w-full bg-slate-950 border border-slate-800 rounded p-2 text-slate-100">
                      <option value="percentage">Percentage Discount</option>
                      <option value="flat">Flat Dollar Discount</option>
                    </select>
                  </div>
                  <div>
                    <label className="text-slate-400 block mb-1">Discount Value</label>
                    <input required type="number" value={discountValue} onChange={(e) => setDiscountValue(parseFloat(e.target.value))} className="w-full bg-slate-950 border border-slate-800 rounded p-2 text-slate-100" />
                  </div>
                  <button type="submit" className="w-full bg-indigo-600 hover:bg-indigo-700 text-white font-bold py-2 rounded text-xs transition mt-2">
                    Generate Coupon
                  </button>
                </form>
              </div>

              {/* Refund Engine Controller */}
              <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-xl space-y-4">
                <h3 className="text-lg font-bold text-white flex items-center">
                  <BarChart3 className="h-5 w-5 mr-2 text-indigo-400" />
                  Issue Refund
                </h3>
                <form onSubmit={handleTriggerRefund} className="space-y-3 text-xs">
                  <div>
                    <label className="text-slate-400 block mb-1">Invoice ID</label>
                    <input required type="text" value={refundInvoiceId} onChange={(e) => setRefundInvoiceId(e.target.value)} className="w-full bg-slate-950 border border-slate-800 rounded p-2 text-slate-100" />
                  </div>
                  <div>
                    <label className="text-slate-400 block mb-1">Refund Amount ($)</label>
                    <input required type="number" value={refundAmount} onChange={(e) => setRefundAmount(parseFloat(e.target.value))} className="w-full bg-slate-950 border border-slate-800 rounded p-2 text-slate-100" />
                  </div>
                  <div className="grid grid-cols-2 gap-2">
                    <div>
                      <label className="text-slate-400 block mb-1">Gateway</label>
                      <select value={refundProvider} onChange={(e) => setRefundProvider(e.target.value)} className="w-full bg-slate-950 border border-slate-800 rounded p-2 text-slate-100">
                        <option value="stripe">Stripe</option>
                        <option value="razorpay">Razorpay</option>
                        <option value="manual">Manual Bank</option>
                      </select>
                    </div>
                    <div>
                      <label className="text-slate-400 block mb-1">Payment ID</label>
                      <input required type="text" value={refundPaymentId} onChange={(e) => setRefundPaymentId(e.target.value)} className="w-full bg-slate-950 border border-slate-800 rounded p-2 text-slate-100" />
                    </div>
                  </div>
                  <button type="submit" className="w-full bg-red-600 hover:bg-red-700 text-white font-bold py-2 rounded text-xs transition mt-2">
                    Initiate Refund
                  </button>
                </form>
              </div>

            </div>

          </div>
        )}
      </div>
    </div>
  )
}
