import { motion } from 'framer-motion'
import KotyaHeader from '../components/KotyaHeader.jsx'
import NotifyToggle from '../components/NotifyToggle.jsx'
import { ErrorBox, Skeleton } from '../components/Common.jsx'
import { api } from '../api.js'
import { useFetch } from '../hooks.js'
import { daysLabel, formatDate } from '../format.js'
import { haptic, openLink } from '../tg.js'

export default function Deadlines() {
  const { data, loading, error, retry } = useFetch(() => api.deadlines(), [])
  const empty = data && data.length === 0

  return (
    <div>
      <KotyaHeader
        mood={empty ? 'idle' : 'tip'}
        text={
          empty
            ? 'Офіційних дат поки немає. Я додам їх, щойно вони з’являться, і нагадаю 🐾'
            : 'Ось найближчі дедлайни. Не проґав! Дати завжди перевіряй на сайті закладу.'
        }
      />
      <div className="mb-4">
        <NotifyToggle />
      </div>

      {error && <ErrorBox message={error.message} onRetry={retry} />}
      {loading && <Skeleton className="h-24" />}

      <div className="space-y-3">
        {(data || []).map((d, i) => (
          <motion.div
            key={d.id}
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: i * 0.05 }}
            className="bg-tg-secondary rounded-2xl p-4"
          >
            <div className="flex items-center justify-between gap-2 mb-1">
              <span className="text-[12px] text-tg-hint">
                {d.flag} {d.country || 'Для всіх'}
              </span>
              <span
                className={`text-[12px] font-semibold rounded-full px-2.5 py-0.5 ${
                  d.days_left <= 7 ? 'bg-tg-button text-tg-buttonText' : 'bg-tg-bg text-tg-hint'
                }`}
              >
                {daysLabel(d.days_left)}
              </span>
            </div>
            <div className="text-[15px] font-semibold text-tg-text leading-snug">{d.title}</div>
            <div className="text-[13px] text-tg-hint mt-0.5">{formatDate(d.date)}</div>
            {d.description && <div className="text-[14px] text-tg-text mt-1.5 leading-snug">{d.description}</div>}
            {d.url && (
              <button
                onClick={() => {
                  haptic.tap()
                  openLink(d.url)
                }}
                className="mt-2 text-sm font-medium text-tg-link"
              >
                🌐 Детальніше
              </button>
            )}
          </motion.div>
        ))}
      </div>
    </div>
  )
}
