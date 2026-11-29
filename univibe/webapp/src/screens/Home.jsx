import KotyaHeader from '../components/KotyaHeader.jsx'
import { ErrorBox, Row, Skeleton } from '../components/Common.jsx'
import { api } from '../api.js'
import { useFetch } from '../hooks.js'
import { userName } from '../tg.js'

export default function Home({ onPick }) {
  const { data, loading, error, retry } = useFetch(() => api.countries(), [])

  return (
    <div>
      <div className="text-xs font-semibold tracking-[0.2em] text-tg-hint mb-2">UNIVIBE</div>
      <KotyaHeader
        mood="happy"
        text={`Привіт, ${userName()}! Я Котя 🐱 Допоможу знайти коледж чи університет. Обери країну!`}
      />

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
