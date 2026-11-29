import KotyaHeader from '../components/KotyaHeader.jsx'
import { ErrorBox, Row, Skeleton } from '../components/Common.jsx'
import { api } from '../api.js'
import { useFetch } from '../hooks.js'

export const KIND_LABEL = { university: 'Університет', college: 'Коледж' }

export default function Universities({ city, onPick }) {
  const { data, loading, error, retry } = useFetch(() => api.universities(city.id), [city.id])

  return (
    <div>
      <KotyaHeader mood="tip" text={`${city.name}: обери заклад, а я розповім усе по поличках.`} />

      {error && <ErrorBox message={error.message} onRetry={retry} />}

      {loading && (
        <div className="space-y-3">
          {[0, 1, 2].map((i) => (
            <Skeleton key={i} className="h-24" />
          ))}
        </div>
      )}

      {data && data.length === 0 && (
        <div className="bg-tg-secondary rounded-2xl p-4 text-center text-[15px]">
          Поки що тут порожньо, але я вже шукаю заклади 🐾
        </div>
      )}

      {data && (
        <div className="space-y-3">
          {data.map((u, i) => (
            <Row key={u.id} index={i} onClick={() => onPick(u)} className="px-4 py-4">
              <div className="flex items-center gap-2 mb-1.5">
                <span className="text-[11px] font-semibold uppercase tracking-wide bg-tg-button text-tg-buttonText rounded-full px-2 py-0.5">
                  {u.short_name || KIND_LABEL[u.kind]}
                </span>
                <span className="text-xs text-tg-hint">{KIND_LABEL[u.kind] || 'Заклад'}</span>
              </div>
              <div className="text-[15px] font-semibold text-tg-text leading-snug">{u.name}</div>
            </Row>
          ))}
        </div>
      )}
    </div>
  )
}
