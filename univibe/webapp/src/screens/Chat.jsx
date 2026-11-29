import { useEffect, useRef, useState } from 'react'
import KotyaHeader from '../components/KotyaHeader.jsx'
import ChatBox from '../components/ChatBox.jsx'

/** Вільний чат із Котею про вступ (не прив'язаний до закладу) */
export default function Chat() {
  const [busy, setBusy] = useState(false)
  const [flash, setFlash] = useState(null)
  const timer = useRef(null)

  useEffect(() => () => clearTimeout(timer.current), [])

  function flashMood(m) {
    setFlash(m === 'idle' ? 'happy' : m)
    clearTimeout(timer.current)
    timer.current = setTimeout(() => setFlash(null), 2600)
  }

  const mood = busy ? 'thinking' : flash || 'idle'
  const text = busy
    ? 'Хмм, зараз підкажу…'
    : flash === 'tip'
      ? 'Ось що я думаю 💡'
      : flash
        ? 'Готово! Мур 🐾'
        : 'Питай про вступ, спеціальності чи життя студента. Я вся увага.'

  return (
    <div>
      <KotyaHeader mood={mood} text={text} />
      <ChatBox onBusy={setBusy} onFlash={flashMood} />
      <p className="text-[11.5px] text-tg-hint mt-4 text-center">
        Котя — ШІ і може помилятися. Умови вступу перевіряй на офіційному сайті закладу.
      </p>
    </div>
  )
}
