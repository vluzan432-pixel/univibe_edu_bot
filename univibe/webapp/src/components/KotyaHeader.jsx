import { useEffect, useRef, useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import Kotya from './Kotya.jsx'
import { haptic } from '../tg.js'

/** Котя + хмаринка з текстом. Котю можна погладити (тап): вона радіє, а телефон муркоче вібрацією. */
export default function KotyaHeader({ mood, text }) {
  const [poked, setPoked] = useState(false)
  const timer = useRef(null)

  useEffect(() => () => clearTimeout(timer.current), [])

  function poke() {
    haptic.tap()
    setPoked(true)
    clearTimeout(timer.current)
    timer.current = setTimeout(() => setPoked(false), 1800)
  }

  const thinking = mood === 'thinking'
  const shownMood = !thinking && poked ? 'happy' : mood
  const shownText = !thinking && poked ? 'Мур-мур! 🐾' : text

  return (
    <div className="flex items-center gap-2 mb-5">
      <button onClick={poke} aria-label="Погладити Котю" className="shrink-0">
        <Kotya mood={shownMood} size={104} />
      </button>
      <div className="flex-1 min-w-0">
        <AnimatePresence mode="wait">
          <motion.div
            key={shownText}
            initial={{ opacity: 0, y: 6, scale: 0.96 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.18 }}
            className="relative bg-tg-secondary text-tg-text rounded-2xl px-4 py-3 text-[15px] leading-snug"
          >
            {shownText}
            <span className="absolute -left-1.5 top-7 w-3 h-3 bg-tg-secondary rotate-45" />
          </motion.div>
        </AnimatePresence>
      </div>
    </div>
  )
}
