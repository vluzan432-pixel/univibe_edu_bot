import WebApp from '@twa-dev/sdk'

export const tg = WebApp

/** Підлаштовує шапку, фон і низ вікна Telegram під тему та схему (світла/темна) */
function applyTheme() {
  try {
    document.documentElement.style.colorScheme = WebApp.colorScheme || 'light'
    if (WebApp.isVersionAtLeast('6.1')) {
      WebApp.setHeaderColor('bg_color')
      WebApp.setBackgroundColor('bg_color')
    }
    if (WebApp.isVersionAtLeast('7.10')) WebApp.setBottomBarColor('bg_color')
  } catch (e) {
    // стара версія Telegram або відкрито не в Telegram
  }
}

export function initTelegram() {
  try {
    WebApp.ready()
    WebApp.expand()
    if (WebApp.disableVerticalSwipes) WebApp.disableVerticalSwipes()
    applyTheme()
    WebApp.onEvent('themeChanged', applyTheme)
  } catch (e) {
    // відкрито не в Telegram, нічого страшного
  }
}

export function inTelegram() {
  return Boolean(WebApp.initData)
}

export function userName() {
  return WebApp.initDataUnsafe?.user?.first_name || 'друже'
}

const safe = (fn) => {
  try {
    fn()
  } catch (e) {
    // вібрація недоступна
  }
}

export const haptic = {
  tap: () => safe(() => WebApp.HapticFeedback.impactOccurred('light')),
  select: () => safe(() => WebApp.HapticFeedback.selectionChanged()),
  success: () => safe(() => WebApp.HapticFeedback.notificationOccurred('success')),
  warning: () => safe(() => WebApp.HapticFeedback.notificationOccurred('warning')),
  error: () => safe(() => WebApp.HapticFeedback.notificationOccurred('error')),
}

export function openLink(url) {
  try {
    WebApp.openLink(url)
  } catch (e) {
    window.open(url, '_blank')
  }
}

/** Параметр startapp з посилання (t.me/бот/застосунок?startapp=uni_5). У браузері для тестів: ?start=uni_5 */
export function startParam() {
  return WebApp.initDataUnsafe?.start_param || new URLSearchParams(window.location.search).get('start') || ''
}

/** Посилання на Mini App з параметром. config приходить з /api/config */
export function appLink(config, param) {
  if (!config?.bot_username) return null
  const base = config.app_short_name
    ? `https://t.me/${config.bot_username}/${config.app_short_name}`
    : `https://t.me/${config.bot_username}`
  return `${base}?startapp=${encodeURIComponent(param)}`
}

/** Відкриває стандартне вікно Telegram «Поділитися» */
export function shareLink(url, text) {
  const share = `https://t.me/share/url?url=${encodeURIComponent(url)}&text=${encodeURIComponent(text)}`
  try {
    WebApp.openTelegramLink(share)
  } catch (e) {
    window.open(share, '_blank')
  }
}

/** Безпечний localStorage (у деяких вебв'ю він недоступний) */
export const store = {
  get(key, fallback) {
    try {
      const raw = window.localStorage.getItem(key)
      return raw === null ? fallback : JSON.parse(raw)
    } catch (e) {
      return fallback
    }
  },
  set(key, value) {
    try {
      window.localStorage.setItem(key, JSON.stringify(value))
    } catch (e) {
      // пам'ять недоступна, не критично
    }
  },
}
