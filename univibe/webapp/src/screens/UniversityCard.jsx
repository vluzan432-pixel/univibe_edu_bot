import { useEffect, useRef, useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import KotyaHeader from '../components/KotyaHeader.jsx'
import ChatBox from '../components/ChatBox.jsx'
import { Skeleton } from '../components/Common.jsx'
import { api } from '../api.js'
import { haptic, openLink } from '../tg.js'
import { useFetch } from '../hooks.js'
import { KIND_LABEL } from './Universities.jsx'

function Answer({ state }) {
  if (state.status === 'loading') {
    return (
      <div className="space-y-2 pt-1">
        <Skeleton className="h-4 w-11/12" />
        <Skeleton className="h-4 w-9/12" />
        <Skeleton className="h-4 w-10/12" />
      </div>
    )
  }
  if (state.status === 'error') {
    return <div className="text-[14px] text-tg-hint pt-1">{state.error}</div>
  }
  const lines = (state.text || '').split('\n').filter((l) => l.trim())
  return (
    <div className="pt-1 space-y-1.5">
      {lines.map((line, i) => (
        <motion.p
          key={i}
          initial={{ opacity: 0, y: 6 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: i * 0.08 }}
          className="text-[14.5px] leading-snug text-tg-text"
        >
          {line}
        </motion.p>
      ))}
      <p className="text-[11.5px] text-tg-hint pt-1">{state.disclaimer}</p>
    </div>
  )
}

export default function UniversityCard({ uni }) {
  const { data: questions } = useFetch(() => api.questions(), [])
  const [open, setOpen] = useState({})
  const [answers, setAnswers] = useState({})
  const [flash, setFlash] = useState(null)
  const [chatBusy, setChatBusy] = useState(false)
  const timer = useRef(null)

  useEffect(() => () => clearTimeout(timer.current), [])

  function flashMood(m) {
    setFlash(m === 'idle' ? 'happy' : m)
    clearTimeout(timer.current)
    timer.current = setTimeout(() => setFlash(null), 2600)
  }

  const busy = chatBusy || Object.values(answers).some((a) => a.status === 'loading')
  const mood = busy ? 'thinking' : flash || 'idle'
  const text = busy
    ? 'Хмм, зараз підкажу…'
    : flash === 'tip'
      ? 'Ось що я думаю 💡'
      : flash
        ? 'Готово! Мур 🐾'
        : 'Тицьни на питання або напиши мені внизу.'

  async function load(key) {
    setAnswers((a) => ({ ...a, [key]: { status: 'loading' } }))
    try {
      const res = await api.ask(uni.id, key)
      setAnswers((a) => ({ ...a, [key]: { status: 'done', text: res.answer, disclaimer: res.disclaimer } }))
      haptic.success()
      flashMood('happy')
    } catch (e) {
      setAnswers((a) => ({ ...a, [key]: { status: 'error', error: e.message } }))
      haptic.error()
    }
  }

  function toggle(key) {
    haptic.select()
    const isOpen = Boolean(open[key])
    setOpen((o) => ({ ...o, [key]: !isOpen }))
    const current = answers[key]
    if (!isOpen && (!current || current.status === 'error')) load(key)
  }

  return (
    <div>
      <div className="bg-tg-secondary rounded-2xl p-4 mb-4">
        <div className="text-[11px] font-semibold uppercase tracking-wide text-tg-hint mb-1">
          {KIND_LABEL[uni.kind] || 'Заклад'} · {uni.city}
        </div>
        <div className="text-[17px] font-bold text-tg-text leading-snug">{uni.name}</div>
        {uni.website && (
          <button
            onClick={() => {
              haptic.tap()
              openLink(uni.website)
            }}
            className="mt-3 text-sm font-medium text-tg-link"
          >
            🌐 Офіційний сайт
          </button>
        )}
      </div>

      <KotyaHeader mood={mood} text={text} />

      <div className="space-y-2.5">
        {(questions || []).map((q, i) => {
          const isOpen = Boolean(open[q.key])
          const state = answers[q.key]
          return (
            <motion.div
              key={q.key}
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: i * 0.06 }}
              className="bg-tg-secondary rounded-2xl overflow-hidden"
            >
              <motion.button
                whileTap={{ scale: 0.98 }}
                onClick={() => toggle(q.key)}
                className="w-full flex items-center gap-3 px-4 py-3.5"
              >
                <span className="text-xl">{q.emoji}</span>
                <span className="flex-1 text-[15px] font-medium text-tg-text">{q.label}</span>
                <motion.span animate={{ rotate: isOpen ? 90 : 0 }} className="text-tg-hint text-xl leading-none">
                  ›
                </motion.span>
              </motion.button>

              <AnimatePresence initial={false}>
                {isOpen && state && (
                  <motion.div
                    key="content"
                    initial={{ height: 0, opacity: 0 }}
                    animate={{ height: 'auto', opacity: 1 }}
                    exit={{ height: 0, opacity: 0 }}
                    transition={{ duration: 0.28, ease: 'easeInOut' }}
                    className="overflow-hidden"
                  >
                    <div className="px-4 pb-4">
                      <Answer state={state} />
                    </div>
                  </motion.div>
                )}
              </AnimatePresence>
            </motion.div>
          )
        })}
      </div>

      <ChatBox uni={uni} onBusy={setChatBusy} onFlash={flashMood} />
    </div>
  )
}
