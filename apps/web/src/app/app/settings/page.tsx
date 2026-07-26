"use client"

import * as React from "react"
import {
  PageContainer,
  PageHeader,
  Button,
  Input,
  SelectInput,
  Toast,
  Card,
  CardHeader,
  CardTitle,
  CardContent,
  Tabs,
  TabsList,
  TabsTrigger,
  TabsContent,
} from "../../../components/ui"
import { useWhiteLabel } from "../../../context/WhiteLabelContext"
import { useFeatureFlags, FeatureFlags } from "../../../context/FeatureFlagContext"
import { useI18n, Locale } from "../../../context/I18nContext"
import { useTheme } from "../../../context/ThemeContext"
import { Shield, Sparkles, Database, Mail, Sliders, Globe, Key, FileText, ToggleLeft, ToggleRight } from "lucide-react"

export default function SettingsPage() {
  const { branding, updateBranding, resetBranding, exportBranding, importBranding } = useWhiteLabel()
  const { flags, toggleFlag, resetFlags } = useFeatureFlags()
  const { locale, setLocale, t, formatDate, formatNumber } = useI18n()
  const { highContrast, toggleHighContrast, reducedMotion, toggleReducedMotion } = useTheme()

  const [toast, setToast] = React.useState<{ message: string; type: "success" | "error" } | null>(null)
  
  // Custom brand states linked to context
  const [appName, setAppName] = React.useState(branding.appName)
  const [shortName, setShortName] = React.useState(branding.shortName)
  const [logoUrl, setLogoUrl] = React.useState(branding.logoUrl)
  const [primaryColor, setPrimaryColor] = React.useState(branding.primaryColor)
  const [secondaryColor, setSecondaryColor] = React.useState(branding.secondaryColor)
  const [typography, setTypography] = React.useState(branding.typography)
  const [supportEmail, setSupportEmail] = React.useState(branding.supportEmail)
  const [supportPhone, setSupportPhone] = React.useState(branding.supportPhone)
  const [website, setWebsite] = React.useState(branding.website)
  const [footerText, setFooterText] = React.useState(branding.footerText)
  const [importJson, setImportJson] = React.useState("")

  React.useEffect(() => {
    setAppName(branding.appName)
    setShortName(branding.shortName)
    setLogoUrl(branding.logoUrl)
    setPrimaryColor(branding.primaryColor)
    setSecondaryColor(branding.secondaryColor)
    setTypography(branding.typography)
    setSupportEmail(branding.supportEmail)
    setSupportPhone(branding.supportPhone)
    setWebsite(branding.website)
    setFooterText(branding.footerText)
  }, [branding])

  const showToast = (message: string, type: "success" | "error" = "success") => {
    setToast({ message, type })
    setTimeout(() => setToast(null), 3000)
  }

  const handleSaveBranding = (e: React.FormEvent) => {
    e.preventDefault()
    updateBranding({
      appName,
      shortName,
      logoUrl,
      primaryColor,
      secondaryColor,
      typography,
      supportEmail,
      supportPhone,
      website,
      footerText,
    })
    showToast("Branding themes and white-label tokens saved", "success")
  }

  const handleExport = () => {
    const config = exportBranding()
    navigator.clipboard.writeText(config)
    showToast("Branding configuration JSON copied to clipboard!", "success")
  }

  const handleImport = () => {
    if (!importJson.trim()) {
      showToast("Please paste branding JSON configuration first", "error")
      return
    }
    const ok = importBranding(importJson)
    if (ok) {
      showToast("Branding configuration imported successfully", "success")
      setImportJson("")
    } else {
      showToast("Invalid branding JSON format", "error")
    }
  }

  const handleReset = () => {
    resetBranding()
    showToast("Branding reset to default organization styles", "success")
  }

  const handleBackup = () => {
    showToast("Database backup sequence initiated...", "success")
    setTimeout(() => {
      showToast("Snapshot database backup success! File: backup_edu_20260725.sql", "success")
    }, 1500)
  }

  const handleRestore = () => {
    if (confirm("Restore database from last safe backup? This action is destructive.")) {
      showToast("Restoring database system snapshot...", "success")
      setTimeout(() => {
        showToast("Database successfully restored.", "success")
      }, 2000)
    }
  }

  const flagKeys = Object.keys(flags) as Array<keyof FeatureFlags>

  return (
    <PageContainer>
      <PageHeader
        title="Enterprise Configuration Deck"
        description="Maintain institutional branding layout styles, audit roles and permissions scopes, configure notifications gateways, and handle SQL backups."
      />

      <Tabs defaultValue="org" className="space-y-6">
        <TabsList className="flex flex-wrap gap-2">
          <TabsTrigger value="org">Institutional Branding</TabsTrigger>
          <TabsTrigger value="flags">Feature Flags</TabsTrigger>
          <TabsTrigger value="locales">Localization</TabsTrigger>
          <TabsTrigger value="gateways">Communication Channels</TabsTrigger>
          <TabsTrigger value="backup">Database & Backups</TabsTrigger>
          <TabsTrigger value="licensing">Licensing & Keys</TabsTrigger>
        </TabsList>

        {/* Branding Tab */}
        <TabsContent value="org">
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="lg:col-span-2">
              <Card className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
                <CardHeader>
                  <CardTitle className="text-sm font-bold flex items-center gap-2">
                    <Sparkles className="h-4 w-4 text-indigo-500" />
                    White-Label Theme Engine Settings
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <form onSubmit={handleSaveBranding} className="space-y-4 text-xs">
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                      <div className="space-y-1.5">
                        <label className="font-semibold block">App Name</label>
                        <Input value={appName} onChange={(e) => setAppName(e.target.value)} />
                      </div>
                      <div className="space-y-1.5">
                        <label className="font-semibold block">Short Name</label>
                        <Input value={shortName} onChange={(e) => setShortName(e.target.value)} />
                      </div>
                    </div>

                    <div className="space-y-1.5">
                      <label className="font-semibold block">Logo URL</label>
                      <Input value={logoUrl} onChange={(e) => setLogoUrl(e.target.value)} />
                    </div>

                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                      <div className="space-y-1.5">
                        <label className="font-semibold block">Primary Color</label>
                        <div className="flex items-center gap-2">
                          <input
                            type="color"
                            className="h-8 w-12 rounded border cursor-pointer border-slate-700 bg-transparent"
                            value={primaryColor}
                            onChange={(e) => setPrimaryColor(e.target.value)}
                          />
                          <Input value={primaryColor} onChange={(e) => setPrimaryColor(e.target.value)} />
                        </div>
                      </div>

                      <div className="space-y-1.5">
                        <label className="font-semibold block">Secondary Color</label>
                        <div className="flex items-center gap-2">
                          <input
                            type="color"
                            className="h-8 w-12 rounded border cursor-pointer border-slate-700 bg-transparent"
                            value={secondaryColor}
                            onChange={(e) => setSecondaryColor(e.target.value)}
                          />
                          <Input value={secondaryColor} onChange={(e) => setSecondaryColor(e.target.value)} />
                        </div>
                      </div>
                    </div>

                    <div className="space-y-1.5">
                      <label className="font-semibold block">Typography</label>
                      <SelectInput
                        id="typo-select"
                        label=""
                        value={typography}
                        onChange={(e) => setTypography(e.target.value as any)}
                        options={[
                          { value: "sans", label: "Sans Serif (Modern / Default)" },
                          { value: "serif", label: "Serif (Editorial / Traditional)" },
                          { value: "mono", label: "Monospace (Data / Tech)" },
                        ]}
                      />
                    </div>

                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                      <div className="space-y-1.5">
                        <label className="font-semibold block">Support Email</label>
                        <Input type="email" value={supportEmail} onChange={(e) => setSupportEmail(e.target.value)} />
                      </div>
                      <div className="space-y-1.5">
                        <label className="font-semibold block">Support Phone</label>
                        <Input value={supportPhone} onChange={(e) => setSupportPhone(e.target.value)} />
                      </div>
                    </div>

                    <div className="space-y-1.5">
                      <label className="font-semibold block">Website</label>
                      <Input value={website} onChange={(e) => setWebsite(e.target.value)} />
                    </div>

                    <div className="space-y-1.5">
                      <label className="font-semibold block">Footer Copyright Text</label>
                      <Input value={footerText} onChange={(e) => setFooterText(e.target.value)} />
                    </div>

                    <div className="flex flex-wrap gap-2 pt-2">
                      <Button type="submit" className="bg-indigo-600 hover:bg-indigo-700 text-white">
                        Apply branding preview
                      </Button>
                      <Button type="button" variant="outline" onClick={handleReset}>
                        Reset to default
                      </Button>
                      <Button type="button" variant="outline" onClick={handleExport}>
                        Export configuration
                      </Button>
                    </div>
                  </form>
                </CardContent>
              </Card>
            </div>

            {/* Live Preview Side Column */}
            <div className="space-y-6">
              <Card className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
                <CardHeader>
                  <CardTitle className="text-sm font-bold">Branding Live Preview</CardTitle>
                </CardHeader>
                <CardContent className="space-y-4 text-xs">
                  <div className="border border-slate-800 rounded-lg p-4 bg-slate-950 flex flex-col items-center text-center space-y-3">
                    <div
                      className="w-12 h-12 rounded-full flex items-center justify-center text-white font-bold"
                      style={{ backgroundColor: primaryColor }}
                    >
                      {shortName ? shortName.substring(0, 2).toUpperCase() : "OS"}
                    </div>
                    <div>
                      <h4 className="font-bold text-slate-100">{appName || "App Title"}</h4>
                      <p className="text-slate-500 text-[10px] mt-0.5">{website || "website.com"}</p>
                    </div>
                    <div className="flex gap-2 w-full pt-2">
                      <button
                        className="flex-1 py-1.5 text-[10px] font-bold rounded text-white"
                        style={{ backgroundColor: primaryColor }}
                      >
                        Primary Color
                      </button>
                      <button
                        className="flex-1 py-1.5 text-[10px] font-bold rounded text-white"
                        style={{ backgroundColor: secondaryColor }}
                      >
                        Secondary Color
                      </button>
                    </div>
                  </div>

                  <div className="border border-slate-800 rounded-lg p-4 space-y-2">
                    <span className="font-bold block text-slate-200">Import settings JSON</span>
                    <textarea
                      placeholder='Paste export branding JSON here e.g. {"appName": "..."}'
                      className="w-full h-24 bg-slate-800 border border-slate-700 text-slate-200 rounded p-2 text-[10px] focus:outline-none"
                      value={importJson}
                      onChange={(e) => setImportJson(e.target.value)}
                    />
                    <Button onClick={handleImport} size="sm" className="w-full bg-slate-800 text-slate-200 border border-slate-700 hover:bg-slate-700">
                      Import Configuration
                    </Button>
                  </div>
                </CardContent>
              </Card>
            </div>
          </div>
        </TabsContent>

        {/* Feature Flags Tab */}
        <TabsContent value="flags">
          <Card className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
            <CardHeader>
              <CardTitle className="text-sm font-bold flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Sliders className="h-4 w-4 text-indigo-500" />
                  Functional Modules Activation
                </div>
                <Button size="sm" onClick={resetFlags} variant="outline">
                  Reset flags
                </Button>
              </CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-slate-400 text-xs mb-4">
                Enable or disable specific features dynamically across this tenant layout framework. Disabling a feature hides it from menus and sidebars.
              </p>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 text-xs">
                {flagKeys.map((flag) => (
                  <div
                    key={flag}
                    className="flex items-center justify-between p-3 rounded-lg border border-slate-800 bg-slate-950"
                  >
                    <div>
                      <span className="font-bold capitalize text-slate-200">{flag}</span>
                      <span className="block text-[10px] text-slate-500">
                        {flags[flag] ? "Module Active" : "Module Inactive"}
                      </span>
                    </div>
                    <button
                      onClick={() => toggleFlag(flag)}
                      className="text-indigo-400 hover:text-indigo-300"
                    >
                      {flags[flag] ? (
                        <ToggleRight className="h-7 w-7 text-indigo-500" />
                      ) : (
                        <ToggleLeft className="h-7 w-7 text-slate-600" />
                      )}
                    </button>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        {/* Localization Tab */}
        <TabsContent value="locales">
          <Card className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
            <CardHeader>
              <CardTitle className="text-sm font-bold flex items-center gap-2">
                <Globe className="h-4 w-4 text-indigo-500" />
                Language & Localization preferences
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4 max-w-xl text-xs">
              <div className="space-y-1.5">
                <label className="font-semibold block">Primary Language</label>
                <SelectInput
                  id="locale-switch"
                  label=""
                  value={locale}
                  onChange={(e) => setLocale(e.target.value as Locale)}
                  options={[
                    { value: "en", label: "English (US) LTR" },
                    { value: "ar", label: "العربية (Arabic) RTL" },
                    { value: "ur", label: "اردو (Urdu) RTL" },
                    { value: "hi", label: "हिन्दी (Hindi) LTR" },
                    { value: "kn", label: "ಕನ್ನಡ (Kannada) LTR" },
                  ]}
                />
              </div>

              <div className="p-3 rounded bg-slate-950 border border-slate-800 space-y-1">
                <span className="font-bold text-slate-200 block">Localization Format Live Previews</span>
                <div className="grid grid-cols-2 gap-2 text-[10px] text-slate-400">
                  <div>Date formatting:</div>
                  <div className="font-mono text-slate-200">{formatDate(new Date())}</div>
                  <div>Numeric format:</div>
                  <div className="font-mono text-slate-200">{formatNumber(15420.75)}</div>
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        {/* Communication Gateways */}
        <TabsContent value="gateways">
          <Card className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
            <CardHeader>
              <CardTitle className="text-sm font-bold flex items-center gap-2">
                <Mail className="h-4 w-4 text-indigo-500" />
                SMS / Email Gateways
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4 max-w-xl text-xs">
              <div className="space-y-1.5">
                <label className="font-semibold block">SMTP Server Host</label>
                <Input value="smtp.greenwood.edu" onChange={() => {}} />
              </div>

              <div className="space-y-1.5">
                <label className="font-semibold block">Twilio Auth Token SID</label>
                <Input type="password" value="ACxxxxxxxxxxxxxxxxxx" onChange={() => {}} />
              </div>

              <Button onClick={() => showToast("Communication gateway details updated", "success")} className="bg-indigo-600 hover:bg-indigo-700 text-white">
                Save Channel Details
              </Button>
            </CardContent>
          </Card>
        </TabsContent>

        {/* Database backup */}
        <TabsContent value="backup">
          <Card className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
            <CardHeader>
              <CardTitle className="text-sm font-bold flex items-center gap-2">
                <Database className="h-4 w-4 text-indigo-500" />
                Database Backup Registry
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4 max-w-xl text-xs">
              <p className="text-slate-400">
                Backups safeguard all students registries, fee paid statements, exam result logs, and general institution metadata.
              </p>

              <div className="flex gap-2">
                <Button onClick={handleBackup} className="bg-indigo-600 hover:bg-indigo-700 text-white">
                  Backup Database
                </Button>
                <Button onClick={handleRestore} variant="outline" className="text-red-600 border-red-200 hover:bg-red-50">
                  Restore Last Snapshot
                </Button>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        {/* Licensing & Security Tab */}
        <TabsContent value="licensing">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6 text-xs">
            <Card className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
              <CardHeader>
                <CardTitle className="text-sm font-bold flex items-center gap-2">
                  <FileText className="h-4 w-4 text-indigo-500" />
                  Subscription Licenses Info
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="flex justify-between border-b border-slate-800 pb-2">
                  <span className="text-slate-400">Plan Tier:</span>
                  <span className="font-bold text-indigo-400">Enterprise SaaS Multi-Tenant License</span>
                </div>
                <div className="flex justify-between border-b border-slate-800 pb-2">
                  <span className="text-slate-400">Seat Limit:</span>
                  <span className="font-mono text-slate-200">Unlimited Active Accounts</span>
                </div>
                <div className="flex justify-between border-b border-slate-800 pb-2">
                  <span className="text-slate-400">Renewal Cycle:</span>
                  <span className="font-mono text-slate-200">Annual (Next: July 2027)</span>
                </div>
              </CardContent>
            </Card>

            <Card className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
              <CardHeader>
                <CardTitle className="text-sm font-bold flex items-center gap-2">
                  <Key className="h-4 w-4 text-indigo-500" />
                  API Keys and Security Accessibility Controls
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="flex items-center justify-between p-2 rounded bg-slate-950 border border-slate-800">
                  <div>
                    <span className="font-bold text-slate-200">High Contrast Mode</span>
                    <span className="block text-[10px] text-slate-500">Improves visibility layout outlines</span>
                  </div>
                  <button onClick={toggleHighContrast} className="text-xs px-2.5 py-1 rounded bg-slate-800 border border-slate-700 text-slate-200 hover:bg-slate-700">
                    {highContrast ? "Disable" : "Enable"}
                  </button>
                </div>

                <div className="flex items-center justify-between p-2 rounded bg-slate-950 border border-slate-800">
                  <div>
                    <span className="font-bold text-slate-200">Reduced Motion Mode</span>
                    <span className="block text-[10px] text-slate-500">Deactivates non-essential micro-animations</span>
                  </div>
                  <button onClick={toggleReducedMotion} className="text-xs px-2.5 py-1 rounded bg-slate-800 border border-slate-700 text-slate-200 hover:bg-slate-700">
                    {reducedMotion ? "Disable" : "Enable"}
                  </button>
                </div>
              </CardContent>
            </Card>
          </div>
        </TabsContent>
      </Tabs>

      {toast && (
        <Toast message={toast.message} type={toast.type} onClose={() => setToast(null)} />
      )}
    </PageContainer>
  )
}
