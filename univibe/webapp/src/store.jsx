import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from 'react'
import { api } from './api.js'
import { haptic } from './tg.js'

const Ctx = createContext({ me: null, config: null, favorites: new Set() })

/** Профіль користувача, шортліст і налаштування бота. Один раз завантажується при старті. */
export function MeProvider({ children }) {
  const [me, setMe] = useState(null) // null, поки не завантажено або немає авторизації (звичайний браузер)
  const [config, setConfig] = useState(null)
  const meRef = useRef(null)

  useEffect(() => {
    meRef.current = me
  }, [me])

  useEffect(() => {
    api.me().then(setMe).catch(() => {})
    api.config().then(setConfig).catch(() => {})
  }, [])

  const favorites = useMemo(() => new Set(me?.favorites || []), [me])

  const toggleFavorite = useCallback(async (id) => {
    const cur = meRef.current
    if (!cur) return
    const has = cur.favorites.includes(id)
    setMe({ ...cur, favorites: has ? cur.favorites.filter((x) => x !== id) : [...cur.favorites, id] })
    haptic.select()
    try {
      if (has) await api.removeFavorite(id)
      else await api.addFavorite(id)
    } catch (e) {
      setMe(cur) // відкат
      haptic.error()
    }
  }, [])

  const setNotify = useCallback(async (enabled) => {
    const cur = meRef.current
    if (!cur) return
    setMe({ ...cur, notify: enabled })
    try {
      await api.setNotify(enabled)
    } catch (e) {
      setMe(cur)
      haptic.error()
    }
  }, [])

  const forgetProfile = useCallback(async () => {
    const cur = meRef.current
    if (!cur) return
    setMe({ ...cur, profile: {} })
    try {
      await api.forgetProfile()
    } catch (e) {
      setMe(cur)
      haptic.error()
    }
  }, [])

  const value = useMemo(
    () => ({ me, config, favorites, toggleFavorite, setNotify, forgetProfile }),
    [me, config, favorites, toggleFavorite, setNotify, forgetProfile],
  )
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>
}

export const useMe = () => useContext(Ctx)
