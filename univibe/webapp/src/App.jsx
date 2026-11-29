import { useCallback, useEffect, useState } from 'react'
import { AnimatePresence, motion } from 'framer-motion'
import Home from './screens/Home.jsx'
import Cities from './screens/Cities.jsx'
import Universities from './screens/Universities.jsx'
import UniversityCard from './screens/UniversityCard.jsx'
import { haptic, inTelegram, tg } from './tg.js'

const START = { screen: 'home', country: null, city: null, uni: null }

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
      if (n.screen === 'uni') return { ...n, screen: 'unis', uni: null }
      if (n.screen === 'unis') return { ...n, screen: 'cities', city: null }
      if (n.screen === 'cities') return START
      return n
    })
  }, [])

  // Кнопка «Назад» Telegram
  useEffect(() => {
    try {
      if (nav.screen === 'home') tg.BackButton.hide()
      else tg.BackButton.show()
      tg.BackButton.onClick(back)
      return () => tg.BackButton.offClick(back)
    } catch (e) {
      return undefined
    }
  }, [nav.screen, back])

  useEffect(() => {
    window.scrollTo(0, 0)
  }, [nav.screen])

  let content = null
  if (nav.screen === 'home') {
    content = <Home onPick={(country) => go({ screen: 'cities', country })} />
  } else if (nav.screen === 'cities') {
    content = <Cities country={nav.country} onPick={(city) => go({ screen: 'unis', city })} />
  } else if (nav.screen === 'unis') {
    content = <Universities city={nav.city} onPick={(uni) => go({ screen: 'uni', uni })} />
  } else {
    content = <UniversityCard uni={nav.uni} />
  }

  return (
    <div className="max-w-md mx-auto px-4 pt-4 pb-12 overflow-x-hidden">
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
