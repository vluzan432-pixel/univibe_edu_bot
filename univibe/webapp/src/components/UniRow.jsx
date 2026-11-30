import { Row } from './Common.jsx'

export const KIND_LABEL = { university: 'Університет', college: 'Коледж' }

/** Рядок із закладом для списків (місто, пошук, шортліст) */
export default function UniRow({ u, index = 0, onClick, showCity = false }) {
  return (
    <Row index={index} onClick={onClick} className="px-4 py-4">
      <div className="flex items-center gap-2 mb-1.5">
        <span className="text-[11px] font-semibold uppercase tracking-wide bg-tg-button text-tg-buttonText rounded-full px-2 py-0.5">
          {u.short_name || KIND_LABEL[u.kind]}
        </span>
        <span className="text-xs text-tg-hint">
          {KIND_LABEL[u.kind] || 'Заклад'}
          {showCity ? ` · ${u.city}, ${u.country}` : ''}
        </span>
      </div>
      <div className="text-[15px] font-semibold text-tg-text leading-snug">{u.name}</div>
    </Row>
  )
}
