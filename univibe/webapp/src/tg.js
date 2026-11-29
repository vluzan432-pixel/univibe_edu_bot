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
