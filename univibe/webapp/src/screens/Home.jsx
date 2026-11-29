import { motion } from 'framer-motion'
import KotyaHeader from '../components/KotyaHeader.jsx'
import { ErrorBox, Row, Skeleton } from '../components/Common.jsx'
import { api } from '../api.js'
import { useFetch } from '../hooks.js'
import { haptic, userName } from '../tg.js'

export default function Home({ onPick, onQuiz, onChat }) {
  const { data, loading, error, retry } = useFetch(() => api.countries(), [])

  return (
    <div>
      <div className="text-xs font-semibold tracking-[0.2em] text-tg-hint mb-2">UNIVIBE</div>
      <KotyaHeader
        mood="happy"
        text={`Привіт, ${userName()}! Я Котя 🐱 Допоможу знайти коледж чи університет. Обери країну або дозволь підібрати за тебе!`}
      />

      <motion.button
        initial={{ opacity: 0, y: 14 }}
        animate={{ opacity: 1, y: 0 }}
        whileTap={{ scale: 0.97 }}
        onClick={() => {
          haptic.tap()
          onQuiz()
        }}
        className="w-full bg-tg-button text-tg-buttonText rounded-2xl px-4 py-4 mb-3 flex items-center gap-3"
      >
        <span className="text-3xl">✨</span>
        <span className="flex-1">
          <span className="block text-[16px] font-bold">Підбери мені ВНЗ</span>
          <span className="block text-[13px] opacity-80">Відповідай на 4 питання, а Котя обере топ-3</span>
        </span>
        <span className="text-xl">›</span>
      </motion.button>

      <motion.button
        initial={{ opacity: 0, y: 14 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.06 }}
        whileTap={{ scale: 0.97 }}
        onClick={() => {
          haptic.tap()
          onChat()
        }}
        className="w-full bg-tg-secondary text-tg-text rounded-2xl px-4 py-3.5 mb-4 flex items-center gap-3"
      >
        <span className="text-2xl">💬</span>
        <span className="flex-1 text-[15px] font-semibold">Запитати Котю про вступ</span>
        <span className="text-xl text-tg-hint">›</span>
      </motion.button>

      {error && <ErrorBox message={error.message} onRetry={retry} />}

      {loading && (
        <div className="grid grid-cols-2 gap-3">
          {[0, 1, 2, 3].map((i) => (
            <Skeleton key={i} className="h-28" />
          ))}
        </div>
      )}

      {data && (
        <div className="grid grid-cols-2 gap-3">
          {data.map((c, i) => (
            <Row key={c.id} index={i} onClick={() => onPick(c)} className="py-5 px-3 flex flex-col items-center gap-2">
              <span className="text-4xl leading-none">{c.flag}</span>
              <span className="text-[15px] font-semibold text-tg-text">{c.name}</span>
            </Row>
          ))}
        </div>
      )}
    </div>
  )
}
