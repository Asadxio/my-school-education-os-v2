"use client"

import * as React from "react"

export type Locale = "en" | "ar" | "ur" | "hi" | "kn"

export interface TranslationDict {
  dashboard: string
  admissions: string
  students: string
  finance: string
  library: string
  hostel: string
  transport: string
  calendar: string
  settings: string
  search: string
  save: string
  cancel: string
  actions: string
  status: string
  language: string
}

export const TRANSLATIONS: Record<Locale, TranslationDict> = {
  en: {
    dashboard: "Dashboard",
    admissions: "Admissions",
    students: "Students",
    finance: "Finance",
    library: "Library",
    hostel: "Hostel",
    transport: "Transport",
    calendar: "Calendar",
    settings: "Settings",
    search: "Search...",
    save: "Save Changes",
    cancel: "Cancel",
    actions: "Actions",
    status: "Status",
    language: "Language",
  },
  ar: {
    dashboard: "لوحة القيادة",
    admissions: "القبول والتسجيل",
    students: "الطلاب",
    finance: "المالية",
    library: "المكتبة",
    hostel: "السكن الداخلي",
    transport: "النقل المدرسي",
    calendar: "التقويم الدراسي",
    settings: "الإعدادات العامة",
    search: "البحث عن...",
    save: "حفظ التعديلات",
    cancel: "إلغاء الأمر",
    actions: "الإجراءات المتاحة",
    status: "الحالة الحالية",
    language: "اللغة المختارة",
  },
  ur: {
    dashboard: "ڈیش بورڈ",
    admissions: "داخلہ جات",
    students: "طلباء",
    finance: "مالیات",
    library: "لائبریری",
    hostel: "ہاسٹل",
    transport: "ٹرانسپورٹ",
    calendar: "کیلنڈر",
    settings: "ترتیبات",
    search: "تلاش کریں...",
    save: "تبدیلیاں محفوظ کریں",
    cancel: "منسوخ کریں",
    actions: "اقدامات",
    status: "حیثیت",
    language: "زبان",
  },
  hi: {
    dashboard: "डैशबोर्ड",
    admissions: "प्रवेश",
    students: "छात्र",
    finance: "वित्त",
    library: "पुस्तकालय",
    hostel: "छात्रावास",
    transport: "परिवहन",
    calendar: "कैलेंडर",
    settings: "सेटिंग्स",
    search: "खोजें...",
    save: "बदलाव सुरक्षित करें",
    cancel: "रद्द करें",
    actions: "कार्रवाई",
    status: "स्थिति",
    language: "भाषा",
  },
  kn: {
    dashboard: "ಡ್ಯಾಶ್‌ಬೋರ್ಡ್",
    admissions: "ಪ್ರವೇಶಗಳು",
    students: "ವಿದ್ಯಾರ್ಥಿಗಳು",
    finance: "ಹಣಕಾಸು",
    library: "ಗ್ರಂಥಾಲಯ",
    hostel: "ವಸತಿ ನಿಲಯ",
    transport: "ಸಾರಿಗೆ",
    calendar: "ಕ್ಯಾಲೆಂಡರ್",
    settings: "ಸಂಯೋಜನೆಗಳು",
    search: "ಹುಡುಕಿ...",
    save: "ಬದಲಾವಣೆ ಉಳಿಸಿ",
    cancel: "ರದ್ದುಗೊಳಿಸಿ",
    actions: "ಕ್ರಮಗಳು",
    status: "ಸ್ಥಿತಿ",
    language: "ಭಾಷೆ",
  },
}

interface I18nContextType {
  locale: Locale
  setLocale: (l: Locale) => void
  t: (key: keyof TranslationDict) => string
  isRtl: boolean
  formatDate: (d: Date | string) => string
  formatNumber: (n: number) => string
}

const I18nContext = React.createContext<I18nContextType | null>(null)

export function I18nProvider({ children }: { children: React.ReactNode }) {
  const [locale, setLocaleState] = React.useState<Locale>("en")

  React.useEffect(() => {
    const saved = localStorage.getItem("locale") as Locale | null
    if (saved && TRANSLATIONS[saved]) {
      setLocaleState(saved)
    }
  }, [])

  const isRtl = locale === "ar" || locale === "ur"

  React.useEffect(() => {
    const html = document.documentElement
    html.setAttribute("lang", locale)
    if (isRtl) {
      html.setAttribute("dir", "rtl")
      html.classList.add("rtl")
    } else {
      html.setAttribute("dir", "ltr")
      html.classList.remove("rtl")
    }
  }, [locale, isRtl])

  const setLocale = (l: Locale) => {
    setLocaleState(l)
    localStorage.setItem("locale", l)
  }

  const t = (key: keyof TranslationDict): string => {
    return TRANSLATIONS[locale][key] || TRANSLATIONS["en"][key] || String(key)
  }

  const formatDate = (d: Date | string): string => {
    const dateObj = typeof d === "string" ? new Date(d) : d
    if (isNaN(dateObj.getTime())) return ""
    
    // Custom mapping for locales
    const options: Intl.DateTimeFormatOptions = {
      year: "numeric",
      month: "long",
      day: "numeric",
    }
    return new Intl.DateTimeFormat(locale, options).format(dateObj)
  }

  const formatNumber = (n: number): string => {
    return new Intl.NumberFormat(locale).format(n)
  }

  return (
    <I18nContext.Provider
      value={{
        locale,
        setLocale,
        t,
        isRtl,
        formatDate,
        formatNumber,
      }}
    >
      {children}
    </I18nContext.Provider>
  )
}

export function useI18n() {
  const context = React.useContext(I18nContext)
  if (!context) {
    throw new Error("useI18n must be used within an I18nProvider")
  }
  return context
}
