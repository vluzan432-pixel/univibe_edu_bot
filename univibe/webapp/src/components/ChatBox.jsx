import { useEffect, useRef, useState } from 'react'
import { AnimatePresence, motion } from 'framer-motion'
import { api } from '../api.js'
import { haptic } from '../tg.js'

const SUGGESTIONS_UNI = ['Які тут найсильніші напрями?', 'Чи складно вступити?', 'Чи є гранти чи стипендії?']
const SUGGESTIONS_FREE = ['Як обрати спеціальність?', 'З чого почати вступ за кордон?', 'Як готуватися до НМТ?']

/** Чат із Котею. Якщо передано uni, розмова в контексті закладу, інакше вільна розмова про вступ. */
export default function ChatBox({ uni, onBusy, onFlash }) {
  const free = !uni
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [sending, setSending] = useState(false)
  const endRef = useRef(null)
  const inputRef = useRef(null)

  useEffect(() => {
    if (messages.length > 0 && endRef.current) {
      endRef.current.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
    }
  }, [messages, sending])

  async function send(text) {
    const msg = (text ?? input).trim()
    if (!msg || sending) return
    haptic.tap()
    const history = messages
      .filter((m) => !m.error)
      .slice(-10)
      .map((m) => ({ role: m.role, content: m.content }))
    setMessages((m) => [...m, { role: 'user', content: msg }])
    setInput('')
    setSending(true)
    onBusy(true)
    try {
      const res = free ? await api.chat(msg, history) : await api.uniChat(uni.id, msg, history)
      setMessages((m) => [...m, { role: 'assistant', content: res.reply }])
      haptic.success()
      onFlash(res.mood)
    } catch (e) {
      setMessages((m) => [...m, { role: 'assistant', content: e.message, error: true }])
      // ліміт запитів: м'яке попередження замість «помилки»
      if (e.status === 429) haptic.warning()
      else haptic.error()
    } finally {
      setSending(false)
      onBusy(false)
    }
  }

  // Коли відкривається клавіатура, піднімаємо поле вводу, щоб його не перекривало
  function onFocus() {
    setTimeout(() => inputRef.current?.scrollIntoView({ behavior: 'smooth', block: 'center' }), 300)
  }

  const suggestions = free ? SUGGESTIONS_FREE : SUGGESTIONS_UNI

  return (
    <div className={free ? '' : 'mt-6'}>
      <div className="text-[15px] font-bold text-tg-text mb-2.5">
        {free ? '💬 Запитай Котю про вступ' : '💬 Спитай Котю про цей заклад'}
      </div>

      <div className="bg-tg-secondary rounded-2xl p-3">
        {messages.length === 0 && (
          <div className="flex flex-wrap gap-2 mb-3">
            {suggestions.map((s) => (
              <button
                key={s}
                onClick={() => send(s)}
                className="bg-tg-bg text-tg-text text-[13px] rounded-full px-3 py-1.5"
              >
                {s}
              </button>
            ))}
          </div>
        )}

        <div className="space-y-2">
          <AnimatePresence initial={false}>
            {messages.map((m, i) => (
              <motion.div
                key={i}
                initial={{ opacity: 0, y: 8, scale: 0.98 }}
                animate={{ opacity: 1, y: 0, scale: 1 }}
                className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}
              >
                <div
                  className={`max-w-[85%] rounded-2xl px-3.5 py-2.5 text-[14.5px] leading-snug whitespace-pre-line ${
                    m.role === 'user'
                      ? 'bg-tg-button text-tg-buttonText'
                      : m.error
                        ? 'bg-tg-bg text-tg-hint'
                        : 'bg-tg-bg text-tg-text'
                  }`}
                >
                  {m.content}
                </div>
              </motion.div>
            ))}
          </AnimatePresence>
          {sending && (
            <div className="flex justify-start">
              <div className="bg-tg-bg text-tg-hint rounded-2xl px-3.5 py-2.5 text-[14.5px]">Котя друкує…</div>
            </div>
          )}
          <div ref={endRef} />
        </div>

        <div className="flex items-center gap-2 mt-3">
          <input
            ref={inputRef}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onFocus={onFocus}
            onKeyDown={(e) => {
              if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault()
                send()
              }
            }}
            maxLength={500}
            enterKeyHint="send"
            placeholder="Напиши питання…"
            className="flex-1 min-w-0 bg-tg-bg text-tg-text rounded-2xl px-4 py-3 text-[16px] outline-none"
          />
          <motion.button
            whileTap={{ scale: 0.9 }}
            onClick={() => send()}
            disabled={sending || !input.trim()}
            className={`bg-tg-button text-tg-buttonText rounded-2xl w-12 h-12 text-xl flex items-center justify-center ${
              sending || !input.trim() ? 'opacity-50' : ''
            }`}
            aria-label="Надіслати"
          >
            ➤
          </motion.button>
        </div>
      </div>
    </div>
  )
}
