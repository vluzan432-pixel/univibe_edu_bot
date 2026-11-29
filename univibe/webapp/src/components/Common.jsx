import { motion } from 'framer-motion'
import { haptic } from '../tg.js'

export function Skeleton({ className = '' }) {
  return (
    <div
      className={`bg-gradient-to-r from-tg-secondary via-tg-bg to-tg-secondary bg-[length:200%_100%] animate-shimmer rounded-2xl ${className}`}
    />
  )
}

export function ErrorBox({ message, onRetry }) {
  return (
    <div className="bg-tg-secondary rounded-2xl p-4 text-center">
      <div className="text-[15px] mb-3">{message || 'Не вдалося завантажити дані'}</div>
      {onRetry && (
        <button
          onClick={() => {
            haptic.tap()
            onRetry()
          }}
          className="bg-tg-button text-tg-buttonText rounded-xl px-4 py-2 text-sm font-medium"
        >
          Спробувати ще раз
        </button>
      )}
    </div>
  )
}

/** Кнопка-рядок зі спливанням по черзі */
export function Row({ index = 0, onClick, children, className = '' }) {
  return (
    <motion.button
      initial={{ opacity: 0, y: 14 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.05, type: 'spring', stiffness: 260, damping: 22 }}
      whileTap={{ scale: 0.97 }}
      onClick={() => {
        haptic.tap()
        onClick()
      }}
      className={`w-full bg-tg-secondary rounded-2xl ${className}`}
    >
      {children}
    </motion.button>
  )
}

export function PrimaryButton({ onClick, disabled, children, className = '' }) {
  return (
    <motion.button
      whileTap={disabled ? undefined : { scale: 0.97 }}
      disabled={disabled}
      onClick={() => {
        if (disabled) return
        haptic.tap()
        onClick()
      }}
      className={`w-full text-center bg-tg-button text-tg-buttonText rounded-2xl py-3.5 text-[16px] font-semibold ${
        disabled ? 'opacity-50' : ''
      } ${className}`}
    >
      {children}
    </motion.button>
  )
}

/** Варіант відповіді (вибраний підсвічується) */
export function Pill({ selected, onClick, children, className = '' }) {
  return (
    <motion.button
      whileTap={{ scale: 0.96 }}
      onClick={() => {
        haptic.select()
        onClick()
      }}
      className={`rounded-2xl px-4 py-3 text-[15px] font-medium ${
        selected ? 'bg-tg-button text-tg-buttonText' : 'bg-tg-secondary text-tg-text'
      } ${className}`}
    >
      {children}
    </motion.button>
  )
}
