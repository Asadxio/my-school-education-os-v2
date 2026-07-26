"use client"

import * as React from "react"
import { CreditCard, Shield, Activity, Receipt, ArrowRight, Check, AlertCircle, RefreshCw, Download } from "lucide-react"

export default function BillingPage() {
  const [subStatus, setSubStatus] = React.useState<any>(null)
  const [invoices, setInvoices] = React.useState<any[]>([])
  const [loading, setLoading] = React.useState(true)
  const [errorMsg, setErrorMsg] = React.useState<string | null>(null)
  const [successMsg, setSuccessMsg] = React.useState<string | null>(null)
  
  const [billingInterval, setBillingInterval] = React.useState<"month" | "year">("month")

  // Mock pricing details matching seeded pricing catalog
  const plans = [
    {
      name: "Starter Plan",
      code: "STARTER",
      price_monthly: 49,
      price_yearly: 490,
      limits: { max_students: 500, max_teachers: 50, max_storage_gb: 10 },
      features: ["Core ERP Access", "Email Reports", "Standard Support"]
    },
    {
      name: "Professional Plan",
      code: "PROFESSIONAL",
      price_monthly: 149,
      price_yearly: 1490,
      limits: { max_students: 2000, max_teachers: 200, max_storage_gb: 100 },
      features: ["Core ERP Access", "AI Insights", "SMS Notifications", "Priority Support"]
    },
    {
      name: "Enterprise Plan",
      code: "ENTERPRISE",
      price_monthly: 399,
      price_yearly: 3990,
      limits: { max_students: -1, max_teachers: -1, max_storage_gb: 1000 },
      features: ["Core ERP Access", "AI Insights", "SMS Notifications", "Custom Features", "Dedicated Account Manager"]
    }
  ]

  React.useEffect(() => {
    fetchData()
  }, [])

  const fetchData = async () => {
    setLoading(true)
    setErrorMsg(null)
    try {
      // Fetch status
      const statusRes = await fetch("/api/v1/billing/status")
      if (statusRes.ok) {
        const statusData = await statusRes.json()
        setSubStatus(statusData)
      }

      // Fetch invoices
      const invoicesRes = await fetch("/api/v1/billing/invoices")
      if (invoicesRes.ok) {
        const invoicesData = await invoicesRes.json()
        setInvoices(invoicesData)
      }
    } catch (e) {
      setErrorMsg("Failed to load billing configurations.")
    } finally {
      setLoading(false)
    }
  }

  const handleSubscribe = async (planCode: string) => {
    setLoading(true)
    setErrorMsg(null)
    setSuccessMsg(null)
    try {
      const res = await fetch("/api/v1/billing/subscribe", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          plan_code: planCode,
          interval: billingInterval,
          currency: "USD",
          region: "US",
          quantity: 1,
          payment_provider: "stripe"
        })
      })
      const data = await res.json()
      if (res.ok) {
        setSuccessMsg(`Successfully subscribed to ${planCode}!`)
        await fetchData()
      } else {
        setErrorMsg(data.detail || "Subscription initiation failed.")
      }
    } catch {
      setErrorMsg("Connection error. Try again.")
    } finally {
      setLoading(false)
    }
  }

  const handleCancel = async () => {
    if (!confirm("Are you sure you want to cancel your subscription?")) return
    setLoading(true)
    setErrorMsg(null)
    setSuccessMsg(null)
    try {
      const res = await fetch("/api/v1/billing/cancel", {
        method: "POST",
        headers: { "Content-Type": "application/json" }
      })
      const data = await res.json()
      if (res.ok) {
        setSuccessMsg("Subscription successfully cancelled.")
        await fetchData()
      } else {
        setErrorMsg(data.detail || "Cancellation failed.")
      }
    } catch {
      setErrorMsg("Connection error.")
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
            <CreditCard className="h-8 w-8 mr-3 text-indigo-400" />
            Billing & Subscription Center
          </h1>
          <p className="text-slate-400 mt-2">Manage your institution plans, limits, and billing history.</p>
        </div>

        {errorMsg && (
          <div className="p-4 bg-red-900/30 border border-red-500/50 rounded-lg flex items-start text-red-200 text-sm">
            <AlertCircle className="h-5 w-5 mr-2 shrink-0 mt-0.5 text-red-400" />
            <span>{errorMsg}</span>
          </div>
        )}

        {successMsg && (
          <div className="p-4 bg-emerald-900/30 border border-emerald-500/50 rounded-lg flex items-start text-emerald-200 text-sm">
            <Check className="h-5 w-5 mr-2 shrink-0 mt-0.5 text-emerald-400" />
            <span>{successMsg}</span>
          </div>
        )}

        {loading ? (
          <div className="flex justify-center items-center py-20">
            <RefreshCw className="h-10 w-10 text-indigo-400 animate-spin mr-3" />
            <span className="text-slate-300 font-semibold">Loading Billing Details...</span>
          </div>
        ) : (
          <div className="space-y-8">

            {/* Active Plan Usage limits */}
            {subStatus && subStatus.status !== "NO_SUBSCRIPTION" && (
              <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-xl space-y-6">
                <div className="flex justify-between items-center">
                  <div>
                    <span className="text-xs font-bold uppercase tracking-wider text-indigo-400">Current Plan</span>
                    <h2 className="text-2xl font-bold text-white mt-1">
                      {subStatus.status === "TRIAL" ? "Free Trial" : "Active Subscription"}
                    </h2>
                  </div>
                  <div className="flex gap-4">
                    {subStatus.status !== "CANCELLED" && (
                      <button onClick={handleCancel} className="bg-red-600 hover:bg-red-700 text-white font-bold py-2 px-4 rounded-lg text-sm transition">
                        Cancel Subscription
                      </button>
                    )}
                  </div>
                </div>

                {/* Progress Limits */}
                <div className="grid grid-cols-1 md:grid-cols-3 gap-6 pt-4 border-t border-slate-800">
                  <div className="space-y-2">
                    <div className="flex justify-between text-xs">
                      <span className="font-semibold text-slate-400">Student Limit</span>
                      <span className="text-slate-200">{subStatus.limits?.max_students === -1 ? "Unlimited" : `${subStatus.limits?.max_students} Students`}</span>
                    </div>
                    <div className="h-2 w-full bg-slate-800 rounded-full overflow-hidden">
                      <div className="h-full bg-indigo-500" style={{ width: subStatus.limits?.max_students === -1 ? "100%" : "30%" }} />
                    </div>
                  </div>

                  <div className="space-y-2">
                    <div className="flex justify-between text-xs">
                      <span className="font-semibold text-slate-400">Teacher/Staff Limit</span>
                      <span className="text-slate-200">{subStatus.limits?.max_teachers === -1 ? "Unlimited" : `${subStatus.limits?.max_teachers} Staff`}</span>
                    </div>
                    <div className="h-2 w-full bg-slate-800 rounded-full overflow-hidden">
                      <div className="h-full bg-indigo-500" style={{ width: subStatus.limits?.max_teachers === -1 ? "100%" : "15%" }} />
                    </div>
                  </div>

                  <div className="space-y-2">
                    <div className="flex justify-between text-xs">
                      <span className="font-semibold text-slate-400">Storage Limit</span>
                      <span className="text-slate-200">{subStatus.limits?.max_storage_gb === -1 ? "Unlimited" : `${subStatus.limits?.max_storage_gb} GB`}</span>
                    </div>
                    <div className="h-2 w-full bg-slate-800 rounded-full overflow-hidden">
                      <div className="h-full bg-indigo-500" style={{ width: subStatus.limits?.max_storage_gb === -1 ? "100%" : "5%" }} />
                    </div>
                  </div>
                </div>
              </div>
            )}

            {/* Plan Comparison section */}
            <div className="space-y-6">
              <div className="flex justify-between items-center">
                <h2 className="text-xl font-bold text-white flex items-center">
                  <Shield className="h-6 w-6 mr-2 text-indigo-400" />
                  Available Plans & Pricing
                </h2>
                
                {/* Interval Toggle */}
                <div className="bg-slate-900 border border-slate-800 p-1 rounded-lg flex items-center">
                  <button onClick={() => setBillingInterval("month")} className={`py-1.5 px-4 rounded-md text-xs font-bold transition ${billingInterval === "month" ? "bg-indigo-600 text-white" : "text-slate-400 hover:text-white"}`}>
                    Monthly
                  </button>
                  <button onClick={() => setBillingInterval("year")} className={`py-1.5 px-4 rounded-md text-xs font-bold transition ${billingInterval === "year" ? "bg-indigo-600 text-white" : "text-slate-400 hover:text-white"}`}>
                    Yearly
                  </button>
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                {plans.map((p) => (
                  <div key={p.code} className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-xl flex flex-col justify-between hover:border-indigo-500/50 transition duration-300">
                    <div>
                      <h3 className="text-lg font-bold text-white">{p.name}</h3>
                      <div className="mt-4 flex items-baseline">
                        <span className="text-4xl font-extrabold text-white">
                          ${billingInterval === "month" ? p.price_monthly : p.price_yearly}
                        </span>
                        <span className="text-slate-400 text-sm ml-2">/{billingInterval}</span>
                      </div>
                      
                      <ul className="mt-6 space-y-3">
                        {p.features.map((f, i) => (
                          <li key={i} className="flex items-center text-slate-300 text-sm">
                            <Check className="h-4 w-4 mr-2 text-emerald-400 shrink-0" />
                            {f}
                          </li>
                        ))}
                      </ul>
                    </div>

                    <div className="mt-8">
                      <button onClick={() => handleSubscribe(p.code)} className="w-full bg-indigo-600 hover:bg-indigo-700 text-white font-bold py-2.5 px-4 rounded-lg text-sm transition flex items-center justify-center">
                        Select Plan
                        <ArrowRight className="ml-2 h-4 w-4" />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Invoices List */}
            <div className="space-y-4">
              <h2 className="text-xl font-bold text-white flex items-center">
                <Receipt className="h-6 w-6 mr-2 text-indigo-400" />
                Invoice Billing History
              </h2>

              <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden shadow-xl">
                {invoices.length === 0 ? (
                  <div className="p-8 text-center text-slate-500 text-sm">No historical invoices found.</div>
                ) : (
                  <table className="w-full text-left border-collapse">
                    <thead>
                      <tr className="bg-slate-950 border-b border-slate-800 text-slate-400 text-xs font-bold uppercase">
                        <th className="py-4 px-6">Invoice Number</th>
                        <th className="py-4 px-6">Billing Period</th>
                        <th className="py-4 px-6">Amount</th>
                        <th className="py-4 px-6">Status</th>
                        <th className="py-4 px-6 text-right">Receipt</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800 text-sm">
                      {invoices.map((inv) => (
                        <tr key={inv.id} className="hover:bg-slate-800/20 transition">
                          <td className="py-4 px-6 font-semibold text-white">{inv.invoice_number}</td>
                          <td className="py-4 px-6 text-slate-300">
                            {new Date(inv.billing_period_start).toLocaleDateString()} - {new Date(inv.billing_period_end).toLocaleDateString()}
                          </td>
                          <td className="py-4 px-6 text-white">${inv.total_amount.toFixed(2)}</td>
                          <td className="py-4 px-6">
                            <span className={`px-2 py-0.5 rounded text-xs font-bold ${
                              inv.status === "PAID" ? "bg-emerald-950 text-emerald-400 border border-emerald-800" :
                              "bg-red-950 text-red-400 border border-red-800"
                            }`}>
                              {inv.status}
                            </span>
                          </td>
                          <td className="py-4 px-6 text-right">
                            {inv.pdf_url && (
                              <a href={inv.pdf_url} download className="inline-flex items-center text-indigo-400 hover:text-indigo-300 text-xs font-bold">
                                <Download className="h-4 w-4 mr-1" />
                                Download PDF
                              </a>
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
              </div>
            </div>

          </div>
        )}
      </div>
    </div>
  )
}
