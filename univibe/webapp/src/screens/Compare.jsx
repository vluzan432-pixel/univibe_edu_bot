import { motion } from 'framer-motion'
import KotyaHeader from '../components/KotyaHeader.jsx'
import { ErrorBox, Skeleton } from '../components/Common.jsx'
import { api } from '../api.js'
import { useFetch } from '../hooks.js'

export default function Compare({ ids }) {
  const { data, loading, error, retry } = useFetch(() => api.compare(ids), [ids.join(',')])

  return (
    <div>
      <KotyaHeader
        mood={loading ? 'thinking' : error ? 'idle' : 'tip'}
        text={loading ? 'Порівнюю, хвилинку…' : error ? 'Не вийшло порівняти.' : data?.summary || 'Ось порівняння!'}
      />

      {error && <ErrorBox message={error.message} onRetry={retry} />}
      {loading && (
        <div className="space-y-3">
          {[0, 1, 2].map((i) => (
            <Skeleton key={i} className="h-28" />
          ))}
        </div>
      )}

      {data && (
        <div>
          <div className="flex flex-wrap gap-2 mb-4">
            {data.universities.map((u) => (
              <span key={u.id} className="text-[12px] font-semibold bg-tg-button text-tg-buttonText rounded-full px-3 py-1">
                {u.short_name || u.name}
              </span>
            ))}
          </div>

          <div className="space-y-3">
            {data.rows.map((row, i) => (
              <motion.div
                key={row.label}
                initial={{ opacity: 0, y: 12 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: i * 0.06 }}
                className="bg-tg-secondary rounded-2xl p-4"
              >
                <div className="text-[13px] font-bold text-tg-hint mb-2">{row.label}</div>
                <div className="space-y-2">
                  {row.values.map((v, j) => (
                    <div key={j} className="text-[14.5px] leading-snug text-tg-text">
                      <span className="font-semibold">{data.universities[j]?.short_name || data.universities[j]?.name}:</span> {v}
                    </div>
                  ))}
                </div>
              </motion.div>
            ))}
          </div>

          {data.verdict && (
            <div className="bg-tg-secondary rounded-2xl p-4 mt-3">
              <div className="text-[13px] font-bold text-tg-hint mb-1.5">🐱 Порада Коті</div>
              <div className="text-[14.5px] leading-snug text-tg-text">{data.verdict}</div>
            </div>
          )}
          <p className="text-[11.5px] text-tg-hint mt-4 text-center">{data.disclaimer}</p>
        </div>
      )}
    </div>
  )
}
