import { tg } from './tg.js'

// Для тестів у браузері: відкрий сайт з ?admin=ТВІЙ_ADMIN_TOKEN
const adminToken = new URLSearchParams(window.location.search).get('admin')

const GET_TIMEOUT = 45000 // холодний старт безкоштовного Render може тривати до ~50 с
const WRITE_TIMEOUT = 75000 // ШІ може відповідати довго, бекенд сам пробує кілька моделей
const sleep = (ms) => new Promise((r) => setTimeout(r, ms))

async function request(path, options = {}, canRetry = !options.method || options.method === 'GET') {
  const headers = { 'Content-Type': 'application/json' }
  if (tg.initData) headers['X-Telegram-Init-Data'] = tg.initData
  if (adminToken) headers['X-Admin-Token'] = adminToken

  const isRead = !options.method || options.method === 'GET'
  const controller = new AbortController()
  const timeout = setTimeout(() => controller.abort(), isRead ? GET_TIMEOUT : WRITE_TIMEOUT)

  let response
  try {
    response = await fetch(path, { ...options, headers, signal: controller.signal })
  } catch (e) {
    clearTimeout(timeout)
    // Один тихий повтор для читання даних: сервер міг просто прокидатися
    if (canRetry) {
      await sleep(1500)
      return request(path, options, false)
    }
    if (e.name === 'AbortError') throw new Error('Котя занадто довго думає. Спробуй ще раз.')
    throw new Error('Немає зв’язку із сервером. Перевір інтернет і спробуй ще раз.')
  }
  clearTimeout(timeout)

  if (!response.ok) {
    let detail = 'Щось пішло не так'
    try {
      const body = await response.json()
      if (typeof body.detail === 'string') detail = body.detail
    } catch (e) {
      // тіло не JSON
    }
    const error = new Error(detail)
    error.status = response.status
    throw error
  }
  return response.json()
}

const json = (method, body) => ({ method, body: JSON.stringify(body) })

export const api = {
  config: () => request('/api/config'),
  countries: () => request('/api/countries'),
  cities: (countryId) => request(`/api/cities?country_id=${countryId}`),
  universities: (cityId) => request(`/api/universities?city_id=${cityId}`),
  searchUniversities: (q) => request(`/api/universities?q=${encodeURIComponent(q)}`),
  university: (id) => request(`/api/universities/${id}`),
  questions: () => request('/api/questions'),
  deadlines: () => request('/api/deadlines'),

  ask: (universityId, questionKey) => request(`/api/universities/${universityId}/ask`, json('POST', { question_key: questionKey })),
  report: (universityId, questionKey, comment = '') =>
    request(`/api/universities/${universityId}/report`, json('POST', { question_key: questionKey, comment })),
  match: (payload) => request('/api/match', json('POST', payload)),
  uniChat: (universityId, message, history = []) =>
    request(`/api/universities/${universityId}/chat`, json('POST', { message, history })),
  chat: (message, history = []) => request('/api/kotya/chat', json('POST', { message, history })),

  compare: (ids) => request('/api/compare', json('POST', { ids })),
  checklist: (countryId) => request(`/api/checklist?country_id=${countryId}`),

  me: () => request('/api/me', { method: 'POST' }),
  setNotify: (enabled) => request('/api/me/notify', json('PUT', { enabled })),
  forgetProfile: () => request('/api/me/profile', { method: 'DELETE' }),
  favorites: () => request('/api/favorites'),
  addFavorite: (id) => request(`/api/favorites/${id}`, { method: 'PUT' }),
  removeFavorite: (id) => request(`/api/favorites/${id}`, { method: 'DELETE' }),

  /** Аналітика: надсилаємо й не чекаємо, помилки ігноруємо */
  track: (name, meta = '') => {
    request('/api/events', json('POST', { name, meta })).catch(() => {})
  },
}
