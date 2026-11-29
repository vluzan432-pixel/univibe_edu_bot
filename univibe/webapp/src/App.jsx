import { useCallback, useEffect, useState } from 'react'
import { AnimatePresence, motion } from 'framer-motion'
import Home from './screens/Home.jsx'
import Cities from './screens/Cities.jsx'
import Universities from './screens/Universities.jsx'
import UniversityCard from './screens/UniversityCard.jsx'
import Quiz from './screens/Quiz.jsx'
import Result from './screens/Result.jsx'
import Chat from './screens/Chat.jsx'
import { haptic, inTelegram, tg } from './tg.js'

const START = { screen: 'home', country: null, city: null, uni: null, match: null, from: null }

const variants = {
  enter: (d) => ({ x: d * 40, opacity: 0 }),
  center: { x: 0, opacity: 1 },
  exit: (d) => ({ x: d * -40, opacity: 0 }),
}

export default function App() {
  const [nav, setNav] = useState(START)
  const [dir, setDir] = useState(1)

  const go = useCallback((next) => {
    setDir(1)
    setNav((n) => ({ ...n, ...next }))
  }, [])

  const back = useCallback(() => {
    setDir(-1)
    setNav((n) => {
      if (n.screen === 'uni') {
        return n.from === 'result'
          ? { ...n, screen: 'result', uni: null, from: null }
          : { ...n, screen: 'unis', uni: null, from: null }
      }
      if (n.screen === 'unis') return { ...n, screen: 'cities', city: null }
      return n.screen === 'home' ? n : START
    })
  }, [])

  // Кнопка «Назад» Telegram (з легкою вібрацією)
  useEffect(() => {
    try {
      if (nav.screen === 'home') tg.BackButton.hide()
      else tg.BackButton.show()
      const handler = () => {
        haptic.tap()
        back()
      }
      tg.BackButton.onClick(handler)
      return () => tg.BackButton.offClick(handler)
    } catch (e) {
      return undefined
    }
  }, [nav.screen, back])

  useEffect(() => {
    window.scrollTo(0, 0)
  }, [nav.screen])

  let content = null
  if (nav.screen === 'home') {
    content = (
      <Home
        onPick={(country) => go({ screen: 'cities', country })}
        onQuiz={() => go({ screen: 'quiz' })}
        onChat={() => go({ screen: 'chat' })}
      />
    )
  } else if (nav.screen === 'cities') {
    content = <Cities country={nav.country} onPick={(city) => go({ screen: 'unis', city })} />
  } else if (nav.screen === 'unis') {
    content = <Universities city={nav.city} onPick={(uni) => go({ screen: 'uni', uni, from: 'unis' })} />
  } else if (nav.screen === 'quiz') {
    content = <Quiz onDone={(match) => go({ screen: 'result', match })} />
  } else if (nav.screen === 'result') {
    content = <Result data={nav.match} onOpen={(uni) => go({ screen: 'uni', uni, from: 'result' })} />
  } else if (nav.screen === 'chat') {
    content = <Chat />
  } else {
    content = <UniversityCard uni={nav.uni} />
  }

  return (
    <div className="app-shell max-w-md mx-auto px-4 overflow-x-hidden">
      {!inTelegram() && nav.screen !== 'home' && (
        <button
          onClick={() => {
            haptic.tap()
            back()
          }}
          className="text-sm text-tg-link mb-3"
        >
          ← Назад
        </button>
      )}
      <AnimatePresence mode="wait" custom={dir} initial={false}>
        <motion.div
          key={nav.screen}
          custom={dir}
          variants={variants}
          initial="enter"
          animate="center"
          exit="exit"
          transition={{ duration: 0.2 }}
        >
          {content}
        </motion.div>
      </AnimatePresence>
    </div>
  )
}
