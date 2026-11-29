import WebApp from '@twa-dev/sdk'

export const tg = WebApp

export function initTelegram() {
  try {
    WebApp.ready()
    WebApp.expand()
    if (WebApp.disableVerticalSwipes) WebApp.disableVerticalSwipes()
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
  error: () => safe(() => WebApp.HapticFeedback.notificationOccurred('error')),
}

export function openLink(url) {
  try {
    WebApp.openLink(url)
  } catch (e) {
    window.open(url, '_blank')
  }
}
