import { motion, AnimatePresence } from 'framer-motion'
import Kotya from './Kotya.jsx'

/** Котя + хмаринка з текстом */
export default function KotyaHeader({ mood, text }) {
  return (
    <div className="flex items-center gap-2 mb-5">
      <Kotya mood={mood} size={104} />
      <div className="flex-1 min-w-0">
        <AnimatePresence mode="wait">
          <motion.div
            key={text}
            initial={{ opacity: 0, y: 6, scale: 0.96 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.18 }}
            className="relative bg-tg-secondary text-tg-text rounded-2xl px-4 py-3 text-[15px] leading-snug"
          >
            {text}
            <span className="absolute -left-1.5 top-7 w-3 h-3 bg-tg-secondary rotate-45" />
          </motion.div>
        </AnimatePresence>
      </div>
    </div>
  )
}
