import { Component } from 'react'

/** Ловить помилки React, щоб замість білого екрана юзер бачив людську заглушку */
export default class ErrorBoundary extends Component {
  state = { failed: false }

  static getDerivedStateFromError() {
    return { failed: true }
  }

  componentDidCatch(error) {
    console.error('UniVibe crashed:', error)
  }

  render() {
    if (!this.state.failed) return this.props.children
    return (
      <div className="max-w-md mx-auto px-4 pt-16 text-center">
        <div className="text-6xl mb-4">🙀</div>
        <div className="text-[17px] font-bold mb-1">Ой, щось зламалось</div>
        <div className="text-[14px] text-tg-hint mb-5">Нічого страшного, спробуй перезавантажити.</div>
        <button
          onClick={() => window.location.reload()}
          className="bg-tg-button text-tg-buttonText rounded-2xl px-6 py-3 text-[15px] font-semibold"
        >
          Перезавантажити
        </button>
      </div>
    )
  }
}
