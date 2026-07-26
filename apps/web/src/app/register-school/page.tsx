"use client"

import * as React from "react"
import { useRouter } from "next/navigation"
import { Building2, ArrowRight, ArrowLeft, CheckCircle2, AlertCircle, RefreshCw, KeyRound, Mail, Phone, Palette, Settings } from "lucide-react"

export default function RegisterSchoolPage() {
  const router = useRouter()
  
  // Onboarding workflow state
  const [requestId, setRequestId] = React.useState<string | null>(null)
  const [step, setStep] = React.useState<number>(1)
  const [status, setStatus] = React.useState<string>("PENDING")
  const [errorMsg, setErrorMsg] = React.useState<string | null>(null)
  const [successMsg, setSuccessMsg] = React.useState<string | null>(null)
  const [loading, setLoading] = React.useState<boolean>(false)

  // Input states
  const [schoolName, setSchoolName] = React.useState("")
  const [schoolEmail, setSchoolEmail] = React.useState("")
  const [schoolPhone, setSchoolPhone] = React.useState("")
  const [location, setLocation] = React.useState("")
  const [schoolType, setSchoolType] = React.useState("K-12")
  const [timezone, setTimezone] = React.useState("UTC")
  const [currency, setCurrency] = React.useState("USD")
  
  const [principalName, setPrincipalName] = React.useState("")
  const [principalEmail, setPrincipalEmail] = React.useState("")
  const [principalPhone, setPrincipalPhone] = React.useState("")
  const [principalPassword, setPrincipalPassword] = React.useState("")

  const [emailToken, setEmailToken] = React.useState("")
  const [phoneOtp, setPhoneOtp] = React.useState("")

  const [academicYearName, setAcademicYearName] = React.useState("Academic Year 2026")
  const [sessionName, setSessionName] = React.useState("Spring 2026")
  const [defaultClasses, setDefaultClasses] = React.useState(["Grade 1", "Grade 2", "Grade 3"])

  const [logoUrl, setLogoUrl] = React.useState("")
  const [primaryColor, setPrimaryColor] = React.useState("#4F46E5")
  const [secondaryColor, setSecondaryColor] = React.useState("#06B6D4")
  const [themeMode, setThemeMode] = React.useState("dark")

  // Check for existing draft on mount
  React.useEffect(() => {
    const savedId = localStorage.getItem("onboarding_draft_id")
    if (savedId) {
      resumeDraft(savedId)
    }
  }, [])

  const resumeDraft = async (id: string) => {
    setLoading(true)
    try {
      const res = await fetch(`/api/v1/onboarding/wizard/resume/${id}`)
      if (res.ok) {
        const data = await res.json()
        setRequestId(data.onboarding_request_id)
        setStep(data.wizard_step)
        setStatus(data.status)
        
        const draft = data.draft_data || {}
        if (draft.school_name) setSchoolName(draft.school_name)
        if (draft.school_email) setSchoolEmail(draft.school_email)
        if (draft.school_phone) setSchoolPhone(draft.school_phone)
        if (draft.location) setLocation(draft.location)
        if (draft.school_type) setSchoolType(draft.school_type)
        if (draft.timezone) setTimezone(draft.timezone)
        if (draft.currency) setCurrency(draft.currency)
        if (draft.principal_name) setPrincipalName(draft.principal_name)
        if (draft.principal_email) setPrincipalEmail(draft.principal_email)
        if (draft.principal_phone) setPrincipalPhone(draft.principal_phone)
        if (draft.principal_password) setPrincipalPassword(draft.principal_password)
        if (draft.logo_url) setLogoUrl(draft.logo_url)
        if (draft.primary_color) setPrimaryColor(draft.primary_color)
        if (draft.secondary_color) setSecondaryColor(draft.secondary_color)
        if (draft.theme_mode) setThemeMode(draft.theme_mode)
      } else {
        localStorage.removeItem("onboarding_draft_id")
      }
    } catch (e) {
      console.error("Failed to resume draft:", e)
    } finally {
      setLoading(false)
    }
  }

  const saveDraft = async (nextStep: number) => {
    if (!requestId) return
    try {
      await fetch("/api/v1/onboarding/wizard/save", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          onboarding_request_id: requestId,
          wizard_step: nextStep,
          draft_data: {
            school_name: schoolName,
            school_email: schoolEmail,
            school_phone: schoolPhone,
            location: location,
            school_type: schoolType,
            timezone: timezone,
            currency: currency,
            principal_name: principalName,
            principal_email: principalEmail,
            principal_phone: principalPhone,
            principal_password: principalPassword,
            logo_url: logoUrl,
            primary_color: primaryColor,
            secondary_color: secondaryColor,
            theme_mode: themeMode
          }
        })
      })
    } catch (e) {
      console.error("Failed to save draft:", e)
    }
  }

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    setErrorMsg(null)
    try {
      const res = await fetch("/api/v1/onboarding/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          school_name: schoolName,
          school_email: schoolEmail,
          school_phone: schoolPhone,
          location: location,
          school_type: schoolType,
          timezone,
          currency,
          principal_name: principalName,
          principal_email: principalEmail,
          principal_phone: principalPhone,
          principal_password: principalPassword
        })
      })

      const data = await res.json()
      if (res.ok) {
        setRequestId(data.onboarding_request_id)
        localStorage.setItem("onboarding_draft_id", data.onboarding_request_id)
        setStep(3) // Transition to verification
        setSuccessMsg("Registration initiated. Verify your email and phone number.")
      } else {
        setErrorMsg(data.detail || "Failed to register school.")
      }
    } catch (err) {
      setErrorMsg("Connection failure. Please try again.")
    } finally {
      setLoading(false)
    }
  }

  const handleVerifyEmail = async () => {
    setLoading(true)
    setErrorMsg(null)
    setSuccessMsg(null)
    try {
      const res = await fetch("/api/v1/onboarding/verify-email", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ school_email: schoolEmail, token: emailToken })
      })
      const data = await res.json()
      if (res.ok) {
        setSuccessMsg("Email successfully verified.")
        setStatus(data.status)
        if (data.status === "VERIFIED" || data.status === "PHONE_VERIFIED" || data.status === "EMAIL_VERIFIED") {
          // If fully verified, move to step 4
          if (data.status === "VERIFIED") {
            setStep(4)
            saveDraft(4)
          }
        }
      } else {
        setErrorMsg(data.detail || "Email verification failed.")
      }
    } catch {
      setErrorMsg("Verification failure.")
    } finally {
      setLoading(false)
    }
  }

  const handleVerifyPhone = async () => {
    setLoading(true)
    setErrorMsg(null)
    setSuccessMsg(null)
    try {
      const res = await fetch("/api/v1/onboarding/verify-phone", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ school_email: schoolEmail, otp: phoneOtp })
      })
      const data = await res.json()
      if (res.ok) {
        setSuccessMsg("Phone successfully verified.")
        setStatus(data.status)
        if (data.status === "VERIFIED" || data.status === "PHONE_VERIFIED" || data.status === "EMAIL_VERIFIED") {
          if (data.status === "VERIFIED") {
            setStep(4)
            saveDraft(4)
          }
        }
      } else {
        setErrorMsg(data.detail || "Phone verification failed.")
      }
    } catch {
      setErrorMsg("Verification failure.")
    } finally {
      setLoading(false)
    }
  }

  const handleProvision = async () => {
    setLoading(true)
    setErrorMsg(null)
    try {
      const res = await fetch("/api/v1/onboarding/provision", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ onboarding_request_id: requestId })
      })
      const data = await res.json()
      if (res.ok) {
        localStorage.removeItem("onboarding_draft_id")
        setStep(8) // Success step
      } else {
        setErrorMsg(data.detail || "Failed to provision school workspace.")
      }
    } catch {
      setErrorMsg("Provisioning process encountered a critical connection issue.")
    } finally {
      setLoading(false)
    }
  }

  const goNext = () => {
    const next = step + 1
    setStep(next)
    saveDraft(next)
  }

  const goBack = () => {
    const prev = step - 1
    setStep(prev)
    saveDraft(prev)
  }

  return (
    <div className="flex-1 min-h-screen bg-slate-950 flex flex-col items-center justify-center p-6 text-slate-100">
      
      {/* Wizard Header */}
      <div className="w-full max-w-3xl mb-8 text-center">
        <div className="flex justify-center mb-3">
          <Building2 className="h-12 w-12 text-indigo-400" />
        </div>
        <h1 className="text-3xl font-extrabold text-white tracking-tight">Onboard Your Institution</h1>
        <p className="text-slate-400 mt-2">Set up your school education platform workspace in minutes</p>

        {/* Step Indicator Progress Bar */}
        <div className="flex justify-between items-center mt-8 px-4">
          {[1, 2, 3, 4, 5, 6, 7, 8].map((s) => (
            <div key={s} className="flex items-center flex-1 last:flex-initial">
              <div className={`h-8 w-8 rounded-full flex items-center justify-center font-bold text-sm transition-all duration-300 ${
                step === s ? "bg-indigo-500 text-white ring-4 ring-indigo-900" :
                step > s ? "bg-emerald-500 text-white" : "bg-slate-800 text-slate-400"
              }`}>
                {s}
              </div>
              {s < 8 && (
                <div className={`h-1 flex-1 mx-2 rounded-full ${
                  step > s ? "bg-emerald-500" : "bg-slate-800"
                }`} />
              )}
            </div>
          ))}
        </div>
      </div>

      {/* Main Wizard Form Container */}
      <div className="w-full max-w-3xl bg-slate-900 border border-slate-800 rounded-xl shadow-2xl p-8">
        
        {errorMsg && (
          <div className="mb-6 p-4 bg-red-900/30 border border-red-500/50 rounded-lg flex items-start text-red-200 text-sm">
            <AlertCircle className="h-5 w-5 mr-2 shrink-0 mt-0.5 text-red-400" />
            <span>{errorMsg}</span>
          </div>
        )}

        {successMsg && (
          <div className="mb-6 p-4 bg-emerald-900/30 border border-emerald-500/50 rounded-lg flex items-start text-emerald-200 text-sm">
            <CheckCircle2 className="h-5 w-5 mr-2 shrink-0 mt-0.5 text-emerald-400" />
            <span>{successMsg}</span>
          </div>
        )}

        {loading && (
          <div className="flex justify-center items-center py-12">
            <RefreshCw className="h-10 w-10 text-indigo-400 animate-spin mr-3" />
            <span className="text-slate-300 font-semibold">Processing...</span>
          </div>
        )}

        {!loading && (
          <div>
            {/* STEP 1: School Profile */}
            {step === 1 && (
              <div className="space-y-6">
                <h2 className="text-xl font-bold text-white flex items-center">
                  <Building2 className="h-6 w-6 mr-2 text-indigo-400" />
                  School Details
                </h2>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                  <div className="space-y-2">
                    <label className="text-xs font-semibold text-slate-300">School Name</label>
                    <input type="text" value={schoolName} onChange={(e) => setSchoolName(e.target.value)} className="w-full bg-slate-800 border border-slate-700 rounded-md py-2 px-3 text-sm text-slate-200 focus:ring-2 focus:ring-indigo-500" required />
                  </div>
                  <div className="space-y-2">
                    <label className="text-xs font-semibold text-slate-300">School Email</label>
                    <input type="email" value={schoolEmail} onChange={(e) => setSchoolEmail(e.target.value)} className="w-full bg-slate-800 border border-slate-700 rounded-md py-2 px-3 text-sm text-slate-200 focus:ring-2 focus:ring-indigo-500" required />
                  </div>
                  <div className="space-y-2">
                    <label className="text-xs font-semibold text-slate-300">School Phone</label>
                    <input type="text" value={schoolPhone} onChange={(e) => setSchoolPhone(e.target.value)} className="w-full bg-slate-800 border border-slate-700 rounded-md py-2 px-3 text-sm text-slate-200 focus:ring-2 focus:ring-indigo-500" required />
                  </div>
                  <div className="space-y-2">
                    <label className="text-xs font-semibold text-slate-300">Location</label>
                    <input type="text" value={location} onChange={(e) => setLocation(e.target.value)} className="w-full bg-slate-800 border border-slate-700 rounded-md py-2 px-3 text-sm text-slate-200 focus:ring-2 focus:ring-indigo-500" required />
                  </div>
                  <div className="space-y-2">
                    <label className="text-xs font-semibold text-slate-300">School Type</label>
                    <select value={schoolType} onChange={(e) => setSchoolType(e.target.value)} className="w-full bg-slate-800 border border-slate-700 rounded-md py-2 px-3 text-sm text-slate-200 focus:ring-2 focus:ring-indigo-500">
                      <option value="K-12">K-12 School</option>
                      <option value="High School">High School</option>
                      <option value="Primary School">Primary School</option>
                      <option value="University">University/College</option>
                    </select>
                  </div>
                  <div className="space-y-2">
                    <label className="text-xs font-semibold text-slate-300">Timezone</label>
                    <select value={timezone} onChange={(e) => setTimezone(e.target.value)} className="w-full bg-slate-800 border border-slate-700 rounded-md py-2 px-3 text-sm text-slate-200 focus:ring-2 focus:ring-indigo-500">
                      <option value="UTC">UTC</option>
                      <option value="America/New_York">EST (New York)</option>
                      <option value="Europe/London">GMT (London)</option>
                      <option value="Asia/Kolkata">IST (India)</option>
                    </select>
                  </div>
                </div>
                <div className="flex justify-end pt-4">
                  <button onClick={() => setStep(2)} className="flex items-center bg-indigo-600 hover:bg-indigo-700 text-white font-bold py-2.5 px-6 rounded-lg text-sm transition-all duration-200 shadow-md">
                    Next: Principal Account
                    <ArrowRight className="ml-2 h-4 w-4" />
                  </button>
                </div>
              </div>
            )}

            {/* STEP 2: Principal Account */}
            {step === 2 && (
              <div className="space-y-6">
                <h2 className="text-xl font-bold text-white flex items-center">
                  <KeyRound className="h-6 w-6 mr-2 text-indigo-400" />
                  Principal Administrator Details
                </h2>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                  <div className="space-y-2">
                    <label className="text-xs font-semibold text-slate-300">Full Name</label>
                    <input type="text" value={principalName} onChange={(e) => setPrincipalName(e.target.value)} className="w-full bg-slate-800 border border-slate-700 rounded-md py-2 px-3 text-sm text-slate-200 focus:ring-2 focus:ring-indigo-500" required />
                  </div>
                  <div className="space-y-2">
                    <label className="text-xs font-semibold text-slate-300">Email Address</label>
                    <input type="email" value={principalEmail} onChange={(e) => setPrincipalEmail(e.target.value)} className="w-full bg-slate-800 border border-slate-700 rounded-md py-2 px-3 text-sm text-slate-200 focus:ring-2 focus:ring-indigo-500" required />
                  </div>
                  <div className="space-y-2">
                    <label className="text-xs font-semibold text-slate-300">Phone Number</label>
                    <input type="text" value={principalPhone} onChange={(e) => setPrincipalPhone(e.target.value)} className="w-full bg-slate-800 border border-slate-700 rounded-md py-2 px-3 text-sm text-slate-200 focus:ring-2 focus:ring-indigo-500" required />
                  </div>
                  <div className="space-y-2">
                    <label className="text-xs font-semibold text-slate-300">Admin Password</label>
                    <input type="password" value={principalPassword} onChange={(e) => setPrincipalPassword(e.target.value)} className="w-full bg-slate-800 border border-slate-700 rounded-md py-2 px-3 text-sm text-slate-200 focus:ring-2 focus:ring-indigo-500" required />
                  </div>
                </div>
                <div className="flex justify-between pt-4">
                  <button onClick={goBack} className="flex items-center text-slate-400 hover:text-white text-sm py-2 px-4">
                    <ArrowLeft className="mr-2 h-4 w-4" />
                    Back
                  </button>
                  <button onClick={handleRegister} className="flex items-center bg-indigo-600 hover:bg-indigo-700 text-white font-bold py-2.5 px-6 rounded-lg text-sm transition-all duration-200 shadow-md">
                    Initiate Verification
                    <ArrowRight className="ml-2 h-4 w-4" />
                  </button>
                </div>
              </div>
            )}

            {/* STEP 3: Verification (Email & Phone OTP) */}
            {step === 3 && (
              <div className="space-y-6">
                <h2 className="text-xl font-bold text-white flex items-center">
                  <Mail className="h-6 w-6 mr-2 text-indigo-400" />
                  Verification Required
                </h2>
                <p className="text-slate-400 text-sm">Please verify the contact details to proceed with provisioning.</p>

                <div className="space-y-6 bg-slate-800/40 p-6 rounded-lg border border-slate-800">
                  {/* Email Token Input */}
                  <div className="space-y-2">
                    <label className="text-xs font-semibold text-slate-300">Email Verification Token</label>
                    <div className="flex gap-4">
                      <input type="text" placeholder="Enter UUID verification token" value={emailToken} onChange={(e) => setEmailToken(e.target.value)} className="flex-1 bg-slate-900 border border-slate-700 rounded-md py-2 px-3 text-sm text-slate-200 focus:ring-2 focus:ring-indigo-500" />
                      <button onClick={handleVerifyEmail} className="bg-indigo-600 hover:bg-indigo-700 text-white py-2 px-6 rounded-md text-sm font-bold transition-all">Verify Email</button>
                    </div>
                  </div>

                  {/* Phone OTP Input */}
                  <div className="space-y-2">
                    <label className="text-xs font-semibold text-slate-300">SMS OTP Code (6 Digits)</label>
                    <div className="flex gap-4">
                      <input type="text" placeholder="------" maxLength={6} value={phoneOtp} onChange={(e) => setPhoneOtp(e.target.value)} className="flex-1 bg-slate-900 border border-slate-700 rounded-md py-2 px-3 text-sm text-slate-200 text-center tracking-widest focus:ring-2 focus:ring-indigo-500" />
                      <button onClick={handleVerifyPhone} className="bg-indigo-600 hover:bg-indigo-700 text-white py-2 px-6 rounded-md text-sm font-bold transition-all">Verify Phone</button>
                    </div>
                  </div>
                </div>

                <div className="flex justify-between pt-4">
                  <button onClick={goBack} className="flex items-center text-slate-400 hover:text-white text-sm py-2 px-4">
                    <ArrowLeft className="mr-2 h-4 w-4" />
                    Back
                  </button>
                  <button onClick={goNext} disabled={status !== "VERIFIED"} className="flex items-center bg-indigo-600 hover:bg-indigo-700 disabled:bg-slate-800 disabled:text-slate-500 text-white font-bold py-2.5 px-6 rounded-lg text-sm transition-all duration-200 shadow-md">
                    Next: Academic Setup
                    <ArrowRight className="ml-2 h-4 w-4" />
                  </button>
                </div>
              </div>
            )}

            {/* STEP 4: Academic Year Setup */}
            {step === 4 && (
              <div className="space-y-6">
                <h2 className="text-xl font-bold text-white flex items-center">
                  <Settings className="h-6 w-6 mr-2 text-indigo-400" />
                  Academic Calendar Setup
                </h2>
                <div className="space-y-4">
                  <div className="space-y-2">
                    <label className="text-xs font-semibold text-slate-300">Academic Year Name</label>
                    <input type="text" value={academicYearName} onChange={(e) => setAcademicYearName(e.target.value)} className="w-full bg-slate-800 border border-slate-700 rounded-md py-2 px-3 text-sm text-slate-200 focus:ring-2 focus:ring-indigo-500" />
                  </div>
                  <div className="space-y-2">
                    <label className="text-xs font-semibold text-slate-300">Active Term Session Name</label>
                    <input type="text" value={sessionName} onChange={(e) => setSessionName(e.target.value)} className="w-full bg-slate-800 border border-slate-700 rounded-md py-2 px-3 text-sm text-slate-200 focus:ring-2 focus:ring-indigo-500" />
                  </div>
                </div>
                <div className="flex justify-between pt-4">
                  <button onClick={goBack} className="flex items-center text-slate-400 hover:text-white text-sm py-2 px-4">
                    <ArrowLeft className="mr-2 h-4 w-4" />
                    Back
                  </button>
                  <button onClick={goNext} className="flex items-center bg-indigo-600 hover:bg-indigo-700 text-white font-bold py-2.5 px-6 rounded-lg text-sm transition-all duration-200 shadow-md">
                    Next: Classes & Sections
                    <ArrowRight className="ml-2 h-4 w-4" />
                  </button>
                </div>
              </div>
            )}

            {/* STEP 5: Classes & Sections Setup */}
            {step === 5 && (
              <div className="space-y-6">
                <h2 className="text-xl font-bold text-white flex items-center">
                  <Building2 className="h-6 w-6 mr-2 text-indigo-400" />
                  Initial Classes Setup
                </h2>
                <p className="text-slate-400 text-sm">Select classes that will be automatically seeded for your school.</p>
                
                <div className="space-y-2 bg-slate-800/40 p-6 rounded-lg border border-slate-800">
                  {defaultClasses.map((cls, idx) => (
                    <div key={idx} className="flex items-center gap-4">
                      <input type="text" value={cls} onChange={(e) => {
                        const next = [...defaultClasses]
                        next[idx] = e.target.value
                        setDefaultClasses(next)
                      }} className="flex-1 bg-slate-950 border border-slate-700 rounded-md py-2 px-3 text-sm text-slate-200 focus:ring-2 focus:ring-indigo-500" />
                    </div>
                  ))}
                  <button onClick={() => setDefaultClasses([...defaultClasses, `Grade ${defaultClasses.length + 1}`])} className="text-indigo-400 hover:text-indigo-300 text-sm mt-2 font-semibold">+ Add another class</button>
                </div>

                <div className="flex justify-between pt-4">
                  <button onClick={goBack} className="flex items-center text-slate-400 hover:text-white text-sm py-2 px-4">
                    <ArrowLeft className="mr-2 h-4 w-4" />
                    Back
                  </button>
                  <button onClick={goNext} className="flex items-center bg-indigo-600 hover:bg-indigo-700 text-white font-bold py-2.5 px-6 rounded-lg text-sm transition-all duration-200 shadow-md">
                    Next: Branding Setup
                    <ArrowRight className="ml-2 h-4 w-4" />
                  </button>
                </div>
              </div>
            )}

            {/* STEP 6: Theme Branding Colors */}
            {step === 6 && (
              <div className="space-y-6">
                <h2 className="text-xl font-bold text-white flex items-center">
                  <Palette className="h-6 w-6 mr-2 text-indigo-400" />
                  White-Label Branding Setup
                </h2>
                <div className="space-y-4">
                  <div className="space-y-2">
                    <label className="text-xs font-semibold text-slate-300">Logo Image URL</label>
                    <input type="text" placeholder="http://example.com/logo.png" value={logoUrl} onChange={(e) => setLogoUrl(e.target.value)} className="w-full bg-slate-800 border border-slate-700 rounded-md py-2 px-3 text-sm text-slate-200 focus:ring-2 focus:ring-indigo-500" />
                  </div>
                  <div className="grid grid-cols-2 gap-6">
                    <div className="space-y-2">
                      <label className="text-xs font-semibold text-slate-300">Primary Color Theme</label>
                      <input type="color" value={primaryColor} onChange={(e) => setPrimaryColor(e.target.value)} className="w-full h-10 bg-slate-800 border border-slate-700 rounded-md p-1 cursor-pointer" />
                    </div>
                    <div className="space-y-2">
                      <label className="text-xs font-semibold text-slate-300">Secondary Accent Color</label>
                      <input type="color" value={secondaryColor} onChange={(e) => setSecondaryColor(e.target.value)} className="w-full h-10 bg-slate-800 border border-slate-700 rounded-md p-1 cursor-pointer" />
                    </div>
                  </div>
                </div>
                <div className="flex justify-between pt-4">
                  <button onClick={goBack} className="flex items-center text-slate-400 hover:text-white text-sm py-2 px-4">
                    <ArrowLeft className="mr-2 h-4 w-4" />
                    Back
                  </button>
                  <button onClick={goNext} className="flex items-center bg-indigo-600 hover:bg-indigo-700 text-white font-bold py-2.5 px-6 rounded-lg text-sm transition-all duration-200 shadow-md">
                    Next: Review & Launch
                    <ArrowRight className="ml-2 h-4 w-4" />
                  </button>
                </div>
              </div>
            )}

            {/* STEP 7: Review Details & Provision */}
            {step === 7 && (
              <div className="space-y-6">
                <h2 className="text-xl font-bold text-white flex items-center">
                  <CheckCircle2 className="h-6 w-6 mr-2 text-indigo-400" />
                  Confirm School Platform Launch
                </h2>
                <p className="text-slate-400 text-sm">Please verify the details before launching the workspace provisioning transaction.</p>

                <div className="space-y-3 bg-slate-800/40 p-6 rounded-lg border border-slate-800 text-sm">
                  <div><strong className="text-slate-400">School Name:</strong> <span className="text-slate-100">{schoolName}</span></div>
                  <div><strong className="text-slate-400">School Email:</strong> <span className="text-slate-100">{schoolEmail}</span></div>
                  <div><strong className="text-slate-400">School Location:</strong> <span className="text-slate-100">{location}</span></div>
                  <div><strong className="text-slate-400">Principal Admin:</strong> <span className="text-slate-100">{principalName} ({principalEmail})</span></div>
                  <div><strong className="text-slate-400">Primary Theme Color:</strong> <span className="px-2 py-0.5 rounded text-xs font-mono" style={{ backgroundColor: primaryColor }}>{primaryColor}</span></div>
                </div>

                <div className="flex justify-between pt-4">
                  <button onClick={goBack} className="flex items-center text-slate-400 hover:text-white text-sm py-2 px-4">
                    <ArrowLeft className="mr-2 h-4 w-4" />
                    Back
                  </button>
                  <button onClick={handleProvision} className="flex items-center bg-emerald-600 hover:bg-emerald-700 text-white font-bold py-2.5 px-6 rounded-lg text-sm transition-all duration-200 shadow-md">
                    Launch Provisioning Workspace
                    <ArrowRight className="ml-2 h-4 w-4" />
                  </button>
                </div>
              </div>
            )}

            {/* STEP 8: Success */}
            {step === 8 && (
              <div className="space-y-6 text-center py-6">
                <div className="flex justify-center">
                  <CheckCircle2 className="h-16 w-16 text-emerald-500" />
                </div>
                <h2 className="text-2xl font-bold text-white">Platform Provisioned Successfully!</h2>
                <p className="text-slate-400 text-sm max-w-md mx-auto">
                  Congratulations! Your My School OS platform workspace has been successfully provisioned. 
                  The Principal credentials have been registered in Keycloak. You can now login.
                </p>

                <div className="pt-6">
                  <button onClick={() => router.push("/login")} className="bg-indigo-600 hover:bg-indigo-700 text-white font-bold py-3 px-8 rounded-lg text-sm transition-all duration-200 shadow-lg">
                    Go to Login Portal
                  </button>
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  )
}
