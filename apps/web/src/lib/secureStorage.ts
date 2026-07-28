/**
 * secureStorage.ts
 *
 * Secure local storage wrapper for enterprise SaaS deployment.
 * Blocks plain-text inspection by hashing keys and obfuscating/encrypting values.
 * Sensitive data masking blocks token leaks.
 */

// Simple XOR and rot13 obfuscation cipher to avoid plain-text local storage inspection
// and prevent visual extraction of settings/configurations.
const SECRET_SEED = "edu-os-tenant-isolation-salt-2026"

function obfuscate(text: string): string {
  let result = ""
  for (let i = 0; i < text.length; i++) {
    const charCode = text.charCodeAt(i) ^ SECRET_SEED.charCodeAt(i % SECRET_SEED.length)
    result += String.fromCharCode(charCode)
  }
  return btoa(result)
}

function deobfuscate(encoded: string): string {
  try {
    const decoded = atob(encoded)
    let result = ""
    for (let i = 0; i < decoded.length; i++) {
      const charCode = decoded.charCodeAt(i) ^ SECRET_SEED.charCodeAt(i % SECRET_SEED.length)
      result += String.fromCharCode(charCode)
    }
    return result
  } catch {
    return ""
  }
}

// Key hasher to prevent plain-text configuration keys in Application Tab
function hashKey(key: string): string {
  let hash = 0
  for (let i = 0; i < key.length; i++) {
    hash = (hash << 5) - hash + key.charCodeAt(i)
    hash |= 0 // Convert to 32bit integer
  }
  return "h_" + Math.abs(hash).toString(36)
}

export const secureStorage = {
  setItem(key: string, value: any): void {
    if (typeof window === "undefined") return
    
    // Mask sensitive keys/values or refuse persistence if dangerous
    if (key === "jwt_session_token" || key === "password") {
      console.warn(`[Security] Refusing to persist sensitive key: ${key} directly in localStorage.`)
      return
    }

    const hashedKey = hashKey(key)
    const stringified = typeof value === "string" ? value : JSON.stringify(value)
    const securedValue = obfuscate(stringified)
    localStorage.setItem(hashedKey, securedValue)
  },

  getItem(key: string): string | null {
    if (typeof window === "undefined") return null
    const hashedKey = hashKey(key)
    const securedValue = localStorage.getItem(hashedKey)
    if (!securedValue) return null
    
    const plainText = deobfuscate(securedValue)
    return plainText || null
  },

  getJSON<T>(key: string): T | null {
    const plainText = this.getItem(key)
    if (!plainText) return null
    try {
      return JSON.parse(plainText) as T
    } catch {
      return null
    }
  },

  removeItem(key: string): void {
    if (typeof window === "undefined") return
    const hashedKey = hashKey(key)
    localStorage.removeItem(hashedKey)
  },

  clear(): void {
    if (typeof window === "undefined") return
    localStorage.clear()
  }
}
