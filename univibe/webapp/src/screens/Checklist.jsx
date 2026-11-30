import { useEffect, useState } from 'react'
import { motion } from 'framer-motion'
import KotyaHeader from '../components/KotyaHeader.jsx'
import { ErrorBox, Row, Skeleton } from '../components/Common.jsx'
import { api } from '../api.js'
import { useFetch } from '../hooks.js'
import { haptic, store } from '../tg.js'

function List({ country }) {
  const { data, loading, error, retry } = useFetch(() => api.checklist(country.id), [country.id])
  const key = `chk:${country.id}`
  const [done, setDone] = useState(() => store.get(key, []))

  useEffect(() => {
    store.set(key, done)
  }, [key, done])

  function toggle(title) {
    haptic.select()
    setDone((d) => (d.includes(title) ? d.filter((t) => t !== title) : [...d, title]))
  }

  const total = data?.items.length || 0
  const count = data ? data.items.filter((i) => done.includes(i.title)).length : 0
  const allDone = total > 0 && count === total

  return (
    <div>
      <KotyaHeader
        mood={loading ? 'thinking' : allDone ? 'happy' : 'tip'}
        text={
          loading
            ? 'Складаю чекліст…'
            : allDone
              ? 'Усе готово! Ти молодець 🎉'
              : `${country.flag} ${country.name}: іди по кроках, а я пояснюю.`
        }
      />
      {error && <ErrorBox message={error.message} onRetry={retry} />}
      {loading && (
        <div className="space-y-3">
          {[0, 1, 2, 3].map((i) => (
            <Skeleton key={i} className="h-16" />
          ))}
        </div>
      )}

      {data && (
        <div>
          <div className="flex items-center gap-3 mb-3">
            <div className="flex-1 h-2 rounded-full bg-tg-secondary overflow-hidden">
              <motion.div className="h-full bg-tg-button" animate={{ width: `${(count / total) * 100}%` }} />
            </div>
            <span className="text-[13px] text-tg-hint">
              {count}/{total}
            </span>
          </div>
          <div className="space-y-2.5">
            {data.items.map((it, i) => {
              const on = done.includes(it.title)
              return (
                <motion.button
                  key={it.title}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: i * 0.04 }}
                  whileTap={{ scale: 0.98 }}
                  onClick={() => toggle(it.title)}
                  className="w-full bg-tg-secondary rounded-2xl px-4 py-3.5 flex gap-3 items-start"
                >
                  <span
                    className={`mt-0.5 w-6 h-6 shrink-0 rounded-full border-2 flex items-center justify-center text-[13px] ${
                      on ? 'bg-tg-button border-tg-button text-tg-buttonText' : 'border-tg-hint'
                    }`}
                  >
                    {on ? '✓' : ''}
                  </span>
                  <span className="flex-1 min-w-0">
                    <span className={`block text-[15px] font-semibold leading-snug ${on ? 'line-through text-tg-hint' : 'text-tg-text'}`}>
                      {i + 1}. {it.title}
                    </span>
                    {it.detail && <span className="block text-[13.5px] text-tg-hint leading-snug mt-0.5">{it.detail}</span>}
                  </span>
                </motion.button>
              )
            })}
          </div>
          <p className="text-[11.5px] text-tg-hint mt-4 text-center">{data.disclaimer}</p>
        </div>
      )}
    </div>
  )
}

/** Чекліст вступу: спершу країна, потім кроки з прогресом (зберігається на пристрої) */
export default function Checklist() {
  const { data, loading, error, retry } = useFetch(() => api.countries(), [])
  const [country, setCountry] = useState(null)

  if (country) return <List country={country} />
  return (
    <div>
      <KotyaHeader mood="tip" text="Для якої країни скласти чекліст вступу?" />
      {error && <ErrorBox message={error.message} onRetry={retry} />}
      {loading && <Skeleton className="h-28" />}
      <div className="grid grid-cols-2 gap-3">
        {(data || []).map((c, i) => (
          <Row key={c.id} index={i} onClick={() => setCountry(c)} className="py-5 px-3 flex flex-col items-center gap-2">
            <span className="text-4xl leading-none">{c.flag}</span>
            <span className="text-[15px] font-semibold text-tg-text">{c.name}</span>
          </Row>
        ))}
      </div>
    </div>
  )
}
