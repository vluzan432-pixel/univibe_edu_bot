import { useEffect, useRef, useState } from 'react'
import KotyaHeader from '../components/KotyaHeader.jsx'
import UniRow from '../components/UniRow.jsx'
import { ErrorBox, Skeleton } from '../components/Common.jsx'
import { api } from '../api.js'

/** Пошук закладу за назвою, скороченням чи містом по всій базі */
export default function Search({ initialQuery = '', onQuery, onPick }) {
  const [query, setQuery] = useState(initialQuery)
  const [state, setState] = useState({ data: null, loading: false, error: null })
  const seq = useRef(0)

  useEffect(() => {
    onQuery(query)
    const q = query.trim()
    if (q.length < 2) {
      setState({ data: null, loading: false, error: null })
      return undefined
    }
    const id = ++seq.current
    setState((s) => ({ ...s, loading: true, error: null }))
    const t = setTimeout(() => {
      api
        .searchUniversities(q)
        .then((data) => id === seq.current && setState({ data, loading: false, error: null }))
        .catch((error) => id === seq.current && setState({ data: null, loading: false, error }))
    }, 300)
    return () => clearTimeout(t)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [query])

  const { data, loading, error } = state
  return (
    <div>
      <KotyaHeader mood="tip" text="Пиши назву, скорочення чи місто: КПІ, Краків, TUM…" />
      <input
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        placeholder="Знайти заклад…"
        enterKeyHint="search"
        className="w-full bg-tg-secondary text-tg-text rounded-2xl px-4 py-3 text-[16px] outline-none mb-3"
      />

      {error && <ErrorBox message={error.message} />}
      {loading && !data && <Skeleton className="h-24" />}
      {data && data.length === 0 && (
        <div className="bg-tg-secondary rounded-2xl p-4 text-center text-[15px]">Нічого не знайшлось 🐾 Спробуй коротший запит.</div>
      )}
      <div className="space-y-3">
        {(data || []).map((u, i) => (
          <UniRow key={u.id} u={u} index={i} showCity onClick={() => onPick(u)} />
        ))}
      </div>
    </div>
  )
}
