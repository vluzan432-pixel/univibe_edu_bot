import { useEffect, useState } from 'react'
import { motion } from 'framer-motion'
import KotyaHeader from '../components/KotyaHeader.jsx'
import { ErrorBox, PrimaryButton, Skeleton } from '../components/Common.jsx'
import { KIND_LABEL } from '../components/UniRow.jsx'
import { api } from '../api.js'
import { useFetch } from '../hooks.js'
import { useMe } from '../store.jsx'
import { haptic } from '../tg.js'

/** Мій шортліст: відкрити заклад, прибрати, обрати 2-3 для порівняння */
export default function Favorites({ onPick, onCompare }) {
  const { me, toggleFavorite } = useMe()
  const { data, loading, error, retry } = useFetch(() => api.favorites(), [])
  const [items, setItems] = useState(null)
  const [selected, setSelected] = useState([])

  useEffect(() => {
    if (data) setItems(data)
  }, [data])

  function remove(id) {
    toggleFavorite(id)
    setItems((list) => list.filter((u) => u.id !== id))
    setSelected((s) => s.filter((x) => x !== id))
  }

  function toggleSelect(id) {
    haptic.select()
    setSelected((s) => {
      if (s.includes(id)) return s.filter((x) => x !== id)
      if (s.length >= 3) {
        haptic.warning()
        return s
      }
      return [...s, id]
    })
  }

  if (!me) {
    return (
      <div>
        <KotyaHeader mood="idle" text="Шортліст працює всередині Telegram. Відкрий мене через бота 🐱" />
      </div>
    )
  }

  const empty = items && items.length === 0
  return (
    <div>
      <KotyaHeader
        mood={empty ? 'idle' : 'happy'}
        text={
          empty
            ? 'Тут поки порожньо. Тицьни ⭐ у картці закладу, і він з’явиться тут.'
            : 'Обери 2-3 заклади, і я їх порівняю.'
        }
      />
      {error && <ErrorBox message={error.message} onRetry={retry} />}
      {loading && <Skeleton className="h-24" />}

      <div className="space-y-3">
        {(items || []).map((u, i) => {
          const on = selected.includes(u.id)
          return (
            <motion.div
              key={u.id}
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: i * 0.04 }}
              className="bg-tg-secondary rounded-2xl flex items-stretch overflow-hidden"
            >
              <button onClick={() => toggleSelect(u.id)} className="pl-4 pr-2 flex items-center" aria-label="Обрати для порівняння">
                <span
                  className={`w-6 h-6 rounded-full border-2 flex items-center justify-center text-[13px] ${
                    on ? 'bg-tg-button border-tg-button text-tg-buttonText' : 'border-tg-hint'
                  }`}
                >
                  {on ? '✓' : ''}
                </span>
              </button>
              <button
                onClick={() => {
                  haptic.tap()
                  onPick(u)
                }}
                className="flex-1 min-w-0 py-3.5 px-2"
              >
                <div className="text-[11px] text-tg-hint mb-0.5">
                  {KIND_LABEL[u.kind]} · {u.city}
                </div>
                <div className="text-[15px] font-semibold text-tg-text leading-snug">{u.name}</div>
              </button>
              <button onClick={() => remove(u.id)} className="px-4 text-xl" aria-label="Прибрати з шортлісту">
                ⭐
              </button>
            </motion.div>
          )
        })}
      </div>

      {selected.length >= 2 && (
        <div className="mt-4">
          <PrimaryButton onClick={() => onCompare(selected)}>⚖️ Порівняти ({selected.length})</PrimaryButton>
        </div>
      )}
    </div>
  )
}
