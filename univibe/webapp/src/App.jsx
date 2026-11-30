import { useCallback, useEffect, useState } from 'react'
import { AnimatePresence, motion } from 'framer-motion'
import Home from './screens/Home.jsx'
import Cities from './screens/Cities.jsx'
import Universities from './screens/Universities.jsx'
import UniversityCard from './screens/UniversityCard.jsx'
import Quiz from './screens/Quiz.jsx'
import Result from './screens/Result.jsx'
import Chat from './screens/Chat.jsx'
import Search from './screens/Search.jsx'
import Favorites from './screens/Favorites.jsx'
import Compare from './screens/Compare.jsx'
import Deadlines from './screens/Deadlines.jsx'
import Checklist from './screens/Checklist.jsx'
import Settings from './screens/Settings.jsx'
import { api } from './api.js'
import { haptic, inTelegram, startParam, tg } from './tg.js'

const START = { screen: 'home', country: null, city: null, uni: null, match: null, from: null, q: '', ids: [] }

// Куди повертатися з картки закладу, залежно від того, звідки її відкрили
const UNI_BACK = { result: 'result', search: 'search', favs: 'favs', link: 'home' }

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
        const target = UNI_BACK[n.from]
        if (target === 'home') return START
        return { ...n, screen: target || 'unis', uni: null, from: null }
      }
      if (n.screen === 'unis') return { ...n, screen: 'cities', city: null }
      if (n.screen === 'compare') return { ...n, screen: 'favs', ids: [] }
      return n.screen === 'home' ? n : START
    })
  }, [])

  // Відкриття закладу за посиланням (t.me/бот/застосунок?startapp=uni_5)
  useEffect(() => {
    const sp = startParam()
    const m = /^uni_(\d+)$/.exec(sp)
    if (!m) return
    api
      .university(Number(m[1]))
      .then((uni) => go({ screen: 'uni', uni, from: 'link' }))
      .catch(() => {})
  }, [go])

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

  const openUni = (from) => (uni) => go({ screen: 'uni', uni, from })

  let content = null
  switch (nav.screen) {
    case 'home':
      content = <Home onPick={(country) => go({ screen: 'cities', country })} onQuiz={() => go({ screen: 'quiz' })} onNav={(screen) => go({ screen })} />
      break
    case 'cities':
      content = <Cities country={nav.country} onPick={(city) => go({ screen: 'unis', city })} />
      break
    case 'unis':
      content = <Universities city={nav.city} onPick={openUni('unis')} />
      break
    case 'quiz':
      content = <Quiz onDone={(match) => go({ screen: 'result', match })} />
      break
    case 'result':
      content = <Result data={nav.match} onOpen={openUni('result')} />
      break
    case 'chat':
      content = <Chat />
      break
    case 'search':
      content = <Search initialQuery={nav.q} onQuery={(q) => setNav((n) => (n.q === q ? n : { ...n, q }))} onPick={openUni('search')} />
      break
    case 'favs':
      content = <Favorites onPick={openUni('favs')} onCompare={(ids) => go({ screen: 'compare', ids })} />
      break
    case 'compare':
      content = <Compare ids={nav.ids} />
      break
    case 'deadlines':
      content = <Deadlines />
      break
    case 'checklist':
      content = <Checklist />
      break
    case 'settings':
      content = <Settings />
      break
    default:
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
