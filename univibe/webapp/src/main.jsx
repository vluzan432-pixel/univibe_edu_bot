import React from 'react'
import ReactDOM from 'react-dom/client'
import { MotionConfig } from 'framer-motion'
import App from './App.jsx'
import ErrorBoundary from './components/ErrorBoundary.jsx'
import { MeProvider } from './store.jsx'
import { initTelegram } from './tg.js'
import './index.css'

initTelegram()

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <ErrorBoundary>
      {/* reducedMotion="user": поважаємо системне налаштування «зменшити рухи» */}
      <MotionConfig reducedMotion="user">
        <MeProvider>
          <App />
        </MeProvider>
      </MotionConfig>
    </ErrorBoundary>
  </React.StrictMode>,
)
