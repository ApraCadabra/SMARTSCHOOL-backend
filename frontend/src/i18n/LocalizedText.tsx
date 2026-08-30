import { localize, useLocale } from './LocaleContext'

/**
 * Used by the JSX runtime wrapper so static JSX text is localized even in
 * legacy pages that have not yet been converted to explicit `t(...)` calls.
 */
export function LocalizedText({ value }: { value: string }) {
  const { language } = useLocale()
  return localize(value, language)
}
