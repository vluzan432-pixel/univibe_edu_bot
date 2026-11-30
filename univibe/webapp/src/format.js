/** «сьогодні», «вчора», «5 дн. тому», «2 міс. тому» */
export function agoLabel(iso) {
  if (!iso) return ''
  const days = Math.floor((Date.now() - new Date(iso).getTime()) / 86400000)
  if (days <= 0) return 'сьогодні'
  if (days === 1) return 'вчора'
  if (days < 30) return `${days} дн. тому`
  return `${Math.floor(days / 30)} міс. тому`
}

/** '2026-07-15' → «15 липня 2026 р.» */
export function formatDate(isoDate) {
  try {
    return new Date(`${isoDate}T00:00:00`).toLocaleDateString('uk-UA', { day: 'numeric', month: 'long', year: 'numeric' })
  } catch (e) {
    return isoDate
  }
}

export function daysLabel(n) {
  if (n <= 0) return 'сьогодні'
  if (n === 1) return 'завтра'
  return `через ${n} дн.`
}

export const BUDGET_LABELS = {
  low: 'недорого',
  medium: 'середній',
  high: 'без обмежень',
  grant: 'тільки безкоштовно (грант)',
  unknown: 'не визначився',
}
