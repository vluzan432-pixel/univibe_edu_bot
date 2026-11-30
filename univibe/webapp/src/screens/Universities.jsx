import { useMemo, useState } from 'react'
import KotyaHeader from '../components/KotyaHeader.jsx'
import UniRow from '../components/UniRow.jsx'
import { ErrorBox, Pill, Skeleton } from '../components/Common.jsx'
import { api } from '../api.js'
import { useFetch } from '../hooks.js'

export { KIND_LABEL } from '../components/UniRow.jsx'

const FILTERS = [
  { key: 'all', label: 'Усі' },
  { key: 'university', label: 'Університети' },
  { key: 'college', label: 'Коледжі' },
]

export default function Universities({ city, onPick }) {
  const { data, loading, error, retry } = useFetch(() => api.universities(city.id), [city.id])
  const [kind, setKind] = useState('all')
  const [query, setQuery] = useState('')

  const hasBothKinds = useMemo(() => data && new Set(data.map((u) => u.kind)).size > 1, [data])
  const visible = useMemo(() => {
    if (!data) return []
    const needle = query.trim().toLowerCase()
    return data.filter(
      (u) =>
        (kind === 'all' || u.kind === kind) &&
        (!needle || u.name.toLowerCase().includes(needle) || u.short_name.toLowerCase().includes(needle)),
    )
  }, [data, kind, query])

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

      {data && data.length > 5 && (
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Пошук за назвою…"
          className="w-full bg-tg-secondary text-tg-text rounded-2xl px-4 py-3 text-[16px] outline-none mb-3"
        />
      )}

      {hasBothKinds && (
        <div className="flex gap-2 mb-3 overflow-x-auto">
          {FILTERS.map((f) => (
            <Pill key={f.key} selected={kind === f.key} onClick={() => setKind(f.key)} className="!px-3.5 !py-2 !text-[13.5px] shrink-0">
              {f.label}
            </Pill>
          ))}
        </div>
      )}

      {data && data.length === 0 && (
        <div className="bg-tg-secondary rounded-2xl p-4 text-center text-[15px]">
          Поки що тут порожньо, але я вже шукаю заклади 🐾
        </div>
      )}
      {data && data.length > 0 && visible.length === 0 && (
        <div className="bg-tg-secondary rounded-2xl p-4 text-center text-[15px]">Нічого не знайшлось, спробуй інакше 🐾</div>
      )}

      <div className="space-y-3">
        {visible.map((u, i) => (
          <UniRow key={u.id} u={u} index={i} onClick={() => onPick(u)} />
        ))}
      </div>
    </div>
  )
}
