import KotyaHeader from '../components/KotyaHeader.jsx'
import { Row } from '../components/Common.jsx'

const FIT = { high: 'Дуже підходить', medium: 'Підходить', low: 'Можна розглянути' }
const MEDALS = ['🥇', '🥈', '🥉']

export default function Result({ data, onOpen }) {
  return (
    <div>
      <KotyaHeader mood="happy" text={data.summary} />

      <div className="space-y-3">
        {data.picks.map((p, i) => (
          <Row key={p.university.id} index={i} onClick={() => onOpen(p.university)} className="px-4 py-4">
            <div className="flex items-center gap-2 mb-2">
              <span className="text-xl">{MEDALS[i] || '⭐'}</span>
              <span className="text-[11px] font-semibold uppercase tracking-wide bg-tg-button text-tg-buttonText rounded-full px-2 py-0.5">
                {FIT[p.fit]}
              </span>
              <span className="text-xs text-tg-hint truncate">
                {p.university.city}, {p.university.country}
              </span>
            </div>
            <div className="text-[16px] font-bold text-tg-text leading-snug mb-1.5">{p.university.name}</div>
            <div className="text-[14px] text-tg-text leading-snug">{p.reason}</div>
            {p.watch_out && <div className="text-[13px] text-tg-hint leading-snug mt-2">⚠️ {p.watch_out}</div>}
            <div className="text-[13px] font-medium text-tg-link mt-3">Докладніше про заклад ›</div>
          </Row>
        ))}
      </div>

      <p className="text-[11.5px] text-tg-hint mt-4 text-center">
        {data.disclaimer || 'Це підказка від ШІ, а не гарантія вступу. Умови перевіряй на офіційному сайті.'}
      </p>
    </div>
  )
}
