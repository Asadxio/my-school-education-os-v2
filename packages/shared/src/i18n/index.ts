/**
 * Internationalization Foundation Contracts
 */

export interface LocaleDefinition {
  code: string;           // e.g. 'en-US', 'ar-SA', 'ur-PK'
  name: string;
  direction: 'ltr' | 'rtl';
  dateFormat: string;
}

export const SUPPORTED_LOCALES: LocaleDefinition[] = [
  { code: 'en-US', name: 'English (US)', direction: 'ltr', dateFormat: 'YYYY-MM-DD' },
  { code: 'ar-SA', name: 'Arabic (Saudi Arabia)', direction: 'rtl', dateFormat: 'YYYY-MM-DD' },
  { code: 'ur-PK', name: 'Urdu (Pakistan)', direction: 'rtl', dateFormat: 'YYYY-MM-DD' },
];
