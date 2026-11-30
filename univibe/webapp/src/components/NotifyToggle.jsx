import { motion } from 'framer-motion'
import { useMe } from '../store.jsx'
import { haptic } from '../tg.js'

/** Перемикач нагадувань про дедлайни від бота */
export default function NotifyToggle() {
  const { me, setNotify } = useMe()
  if (!me) return null
  const on = me.notify
  return (
    <button
      onClick={() => {
        haptic.select()
        setNotify(!on)
      }}
      className="w-full bg-tg-secondary rounded-2xl px-4 py-3.5 flex items-center gap-3"
    >
      <span className="text-2xl">🔔</span>
      <span className="flex-1">
        <span className="block text-[15px] font-semibold text-tg-text">Нагадувати про дедлайни</span>
        <span className="block text-[12.5px] text-tg-hint">Котя напише в чат за тиждень і за день</span>
      </span>
      <span className={`w-12 h-7 rounded-full p-0.5 flex ${on ? 'bg-tg-button justify-end' : 'bg-tg-hint/40 justify-start'}`}>
        <motion.span layout transition={{ type: 'spring', stiffness: 500, damping: 30 }} className="w-6 h-6 rounded-full bg-white" />
      </span>
    </button>
  )
}
