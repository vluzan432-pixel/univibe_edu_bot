import { tg } from './tg.js'

// Для тестів у браузері: відкрий сайт з ?admin=ТВІЙ_ADMIN_TOKEN
const adminToken = new URLSearchParams(window.location.search).get('admin')

async function request(path, options = {}) {
  const headers = { 'Content-Type': 'application/json' }
  if (tg.initData) headers['X-Telegram-Init-Data'] = tg.initData
  if (adminToken) headers['X-Admin-Token'] = adminToken

  let response
  try {
    response = await fetch(path, { ...options, headers })
  } catch (e) {
    throw new Error('Немає зв’язку із сервером. Перевір інтернет і спробуй ще раз.')
  }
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

export const api = {
  countries: () => request('/api/countries'),
  cities: (countryId) => request(`/api/cities?country_id=${countryId}`),
  universities: (cityId) => request(`/api/universities?city_id=${cityId}`),
  questions: () => request('/api/questions'),
  ask: (universityId, questionKey) =>
    request(`/api/universities/${universityId}/ask`, {
      method: 'POST',
      body: JSON.stringify({ question_key: questionKey }),
    }),
  match: (payload) =>
    request('/api/match', { method: 'POST', body: JSON.stringify(payload) }),
  uniChat: (universityId, message, history = []) =>
    request(`/api/universities/${universityId}/chat`, {
      method: 'POST',
      body: JSON.stringify({ message, history }),
    }),
  chat: (message, history = []) =>
    request('/api/kotya/chat', {
      method: 'POST',
      body: JSON.stringify({ message, history }),
    }),
}
