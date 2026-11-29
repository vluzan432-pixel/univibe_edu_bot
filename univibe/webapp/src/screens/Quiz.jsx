import { useState } from 'react'
import { AnimatePresence, motion } from 'framer-motion'
import KotyaHeader from '../components/KotyaHeader.jsx'
import { ErrorBox, Pill, PrimaryButton, Skeleton } from '../components/Common.jsx'
import { api } from '../api.js'
import { useFetch } from '../hooks.js'
import { haptic } from '../tg.js'

const INTERESTS = [
  'IT і програмування',
  'Дизайн',
  'Медицина',
  'Економіка і бізнес',
  'Право',
  'Мистецтво і кіно',
  'Інженерія',
  'Журналістика',
  'Педагогіка',
]

const BUDGETS = [
  { key: 'free', emoji: '🎓', label: 'Лише безкоштовно / бюджет' },
  { key: 'low', emoji: '💰', label: 'Недорого' },
  { key: 'any', emoji: '✨', label: 'Бюджет не обмежує' },
  { key: 'unknown', emoji: '🤷', label: 'Ще не знаю' },
]

const STEP_TEXT = [
  'Де б ти хотів(ла) вчитися?',
  'Що тебе цікавить? Обери кілька або напиши своє.',
  'Які в тебе бали чи успішність? Можна приблизно, а можна пропустити.',
  'І останнє: який бюджет на навчання?',
]

const slide = {
  enter: { x: 30, opacity: 0 },
  center: { x: 0, opacity: 1 },
  exit: { x: -30, opacity: 0 },
}

export default function Quiz({ onDone }) {
  const { data: countries, loading, error, retry } = useFetch(() => api.countries(), [])
  const [step, setStep] = useState(0)
  const [countryId, setCountryId] = useState(null)
  const [picked, setPicked] = useState([])
  const [custom, setCustom] = useState('')
  const [scores, setScores] = useState('')
  const [budget, setBudget] = useState(null)
  const [submitting, setSubmitting] = useState(false)
  const [submitError, setSubmitError] = useState(null)

  const toggleInterest = (name) =>
    setPicked((p) => (p.includes(name) ? p.filter((x) => x !== name) : [...p, name]))

  async function submit(chosenBudget) {
    setSubmitting(true)
    setSubmitError(null)
    const interests = [...picked, custom.trim()].filter(Boolean).join(', ')
    try {
      const result = await api.match({
        country_id: countryId,
        interests,
        scores: scores.trim(),
        budget: chosenBudget,
      })
      haptic.success()
      onDone(result)
    } catch (e) {
      haptic.error()
      setSubmitError(e.message)
      setSubmitting(false)
    }
  }

  if (submitting) {
    return (
      <div>
        <KotyaHeader mood="thinking" text="Думаю, порівнюю, прикидаю… 🐾" />
        <div className="space-y-3">
          <Skeleton className="h-24" />
          <Skeleton className="h-24" />
          <Skeleton className="h-24" />
        </div>
      </div>
    )
  }

  const canNext1 = picked.length > 0 || custom.trim().length > 0

  return (
    <div>
      <div className="h-1.5 bg-tg-secondary rounded-full overflow-hidden mb-4">
        <motion.div
          className="h-full bg-tg-button rounded-full"
          animate={{ width: `${((step + 1) / 4) * 100}%` }}
          transition={{ type: 'spring', stiffness: 120, damping: 20 }}
        />
      </div>

      <KotyaHeader mood={step === 3 ? 'tip' : 'idle'} text={STEP_TEXT[step]} />

      {submitError && (
        <div className="mb-4">
          <ErrorBox message={submitError} onRetry={() => submit(budget || 'unknown')} />
        </div>
      )}

      <AnimatePresence mode="wait" initial={false}>
        <motion.div
          key={step}
          variants={slide}
          initial="enter"
          animate="center"
          exit="exit"
          transition={{ duration: 0.18 }}
        >
          {step === 0 && (
            <div>
              {error && <ErrorBox message={error.message} onRetry={retry} />}
              {loading && (
                <div className="space-y-2.5">
                  <Skeleton className="h-12" />
                  <Skeleton className="h-12" />
                </div>
              )}
              {countries && (
                <div className="grid grid-cols-2 gap-2.5">
                  {countries.map((c) => (
                    <Pill
                      key={c.id}
                      selected={countryId === c.id}
                      onClick={() => {
                        setCountryId(c.id)
                        setTimeout(() => setStep(1), 180)
                      }}
                    >
                      {c.flag} {c.name}
                    </Pill>
                  ))}
                  <Pill
                    selected={false}
                    className="col-span-2 text-center"
                    onClick={() => {
                      setCountryId(null)
                      setTimeout(() => setStep(1), 180)
                    }}
                  >
                    🌍 Не важливо, покажи все
                  </Pill>
                </div>
              )}
            </div>
          )}

          {step === 1 && (
            <div>
              <div className="flex flex-wrap gap-2 mb-3">
                {INTERESTS.map((name) => (
                  <Pill key={name} selected={picked.includes(name)} onClick={() => toggleInterest(name)} className="!px-3.5 !py-2.5">
                    {name}
                  </Pill>
                ))}
              </div>
              <input
                value={custom}
                onChange={(e) => setCustom(e.target.value)}
                maxLength={120}
                placeholder="Щось інше, наприклад: ветеринарія"
                className="w-full bg-tg-secondary text-tg-text rounded-2xl px-4 py-3 text-[16px] outline-none mb-4"
              />
              <PrimaryButton disabled={!canNext1} onClick={() => setStep(2)}>
                Далі
              </PrimaryButton>
            </div>
          )}

          {step === 2 && (
            <div>
              <textarea
                value={scores}
                onChange={(e) => setScores(e.target.value)}
                maxLength={250}
                rows={3}
                placeholder="Наприклад: НМТ 170/180/160 або середній бал атестата 10.5"
                className="w-full bg-tg-secondary text-tg-text rounded-2xl px-4 py-3 text-[16px] outline-none mb-4 resize-none"
              />
              <PrimaryButton onClick={() => setStep(3)}>{scores.trim() ? 'Далі' : 'Пропустити'}</PrimaryButton>
            </div>
          )}

          {step === 3 && (
            <div className="space-y-2.5">
              {BUDGETS.map((b) => (
                <Pill
                  key={b.key}
                  selected={budget === b.key}
                  className="w-full"
                  onClick={() => setBudget(b.key)}
                >
                  {b.emoji} {b.label}
                </Pill>
              ))}
              <div className="pt-2">
                <PrimaryButton disabled={!budget} onClick={() => submit(budget)}>
                  ✨ Підібрати
                </PrimaryButton>
              </div>
            </div>
          )}
        </motion.div>
      </AnimatePresence>

      {step > 0 && (
        <button
          onClick={() => {
            haptic.tap()
            setStep((s) => s - 1)
          }}
          className="mt-4 text-sm text-tg-link"
        >
          ← Крок назад
        </button>
      )}
    </div>
  )
}
