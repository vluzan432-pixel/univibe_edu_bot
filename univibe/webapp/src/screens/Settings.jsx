import KotyaHeader from '../components/KotyaHeader.jsx'
import NotifyToggle from '../components/NotifyToggle.jsx'
import { PrimaryButton } from '../components/Common.jsx'
import { BUDGET_LABELS } from '../format.js'
import { useMe } from '../store.jsx'
import { haptic } from '../tg.js'

export default function Settings() {
  const { me, forgetProfile } = useMe()
  const p = me?.profile || {}
  const rows = [
    ['Країна', p.country],
    ['Інтереси', p.interests],
    ['Бали', p.scores],
    ['Бюджет', p.budget && p.budget !== 'unknown' ? BUDGET_LABELS[p.budget] : ''],
  ].filter(([, v]) => v)

  if (!me) {
    return <KotyaHeader mood="idle" text="Налаштування працюють всередині Telegram. Відкрий мене через бота 🐱" />
  }

  return (
    <div>
      <KotyaHeader mood="idle" text="Тут можна вимкнути нагадування й стерти те, що я пам’ятаю про тебе." />
      <div className="space-y-4">
        <NotifyToggle />

        <div className="bg-tg-secondary rounded-2xl p-4">
          <div className="text-[15px] font-semibold text-tg-text mb-2">🧠 Що пам’ятає Котя</div>
          {rows.length === 0 ? (
            <div className="text-[14px] text-tg-hint">Поки нічого. Пройди анкету «Підбери мені ВНЗ», і я запам’ятаю твої відповіді, щоб не питати двічі.</div>
          ) : (
            <div className="space-y-1.5">
              {rows.map(([k, v]) => (
                <div key={k} className="text-[14px] text-tg-text">
                  <span className="text-tg-hint">{k}:</span> {v}
                </div>
              ))}
            </div>
          )}
        </div>

        {rows.length > 0 && (
          <PrimaryButton
            onClick={() => {
              haptic.warning()
              forgetProfile()
            }}
            className="!bg-tg-secondary !text-tg-text"
          >
            🗑 Забути мої відповіді
          </PrimaryButton>
        )}
      </div>
    </div>
  )
}
