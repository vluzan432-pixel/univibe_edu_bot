import KotyaHeader from '../components/KotyaHeader.jsx'
import { ErrorBox, Row, Skeleton } from '../components/Common.jsx'
import { api } from '../api.js'
import { useFetch } from '../hooks.js'

export default function Cities({ country, onPick }) {
  const { data, loading, error, retry } = useFetch(() => api.cities(country.id), [country.id])

  return (
    <div>
      <KotyaHeader mood="idle" text={`${country.flag} ${country.name}, гарний вибір! Яке місто цікавить?`} />

      {error && <ErrorBox message={error.message} onRetry={retry} />}

      {loading && (
        <div className="space-y-3">
          {[0, 1, 2].map((i) => (
            <Skeleton key={i} className="h-14" />
          ))}
        </div>
      )}

      {data && (
        <div className="space-y-3">
          {data.map((c, i) => (
            <Row key={c.id} index={i} onClick={() => onPick(c)} className="px-4 py-4 flex items-center justify-between">
              <span className="text-[16px] font-medium text-tg-text">{c.name}</span>
              <span className="text-tg-hint text-xl leading-none">›</span>
            </Row>
          ))}
        </div>
      )}
    </div>
  )
}
