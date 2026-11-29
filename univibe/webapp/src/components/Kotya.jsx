import { motion, AnimatePresence } from 'framer-motion'

const INK = '#3b2a20'
const FUR = '#ffb067'
const FUR_LIGHT = '#ffe6c9'
const PINK = '#ff8fa3'

function Eyes({ mood }) {
  if (mood === 'happy') {
    return (
      <g fill="none" stroke={INK} strokeWidth="4.5" strokeLinecap="round">
        <path d="M70 95 Q78 82 86 95" />
        <path d="M114 95 Q122 82 130 95" />
      </g>
    )
  }
  const look = mood === 'thinking' ? { x: 4, y: -4 } : { x: 0, y: 0 }
  return (
    <motion.g animate={look} transition={{ type: 'spring', stiffness: 200, damping: 15 }}>
      <motion.g
        animate={{ scaleY: [1, 1, 0.08, 1] }}
        transition={{ duration: 4, repeat: Infinity, times: [0, 0.92, 0.96, 1] }}
      >
        <ellipse cx="78" cy="92" rx="7" ry="9" fill={INK} />
        <ellipse cx="122" cy="92" rx="7" ry="9" fill={INK} />
        <circle cx="80.5" cy="88.5" r="2.6" fill="#fff" />
        <circle cx="124.5" cy="88.5" r="2.6" fill="#fff" />
      </motion.g>
    </motion.g>
  )
}

function Mouth({ mood }) {
  if (mood === 'happy') {
    return <path d="M90 111 Q100 129 110 111 Z" fill="#e5566d" stroke={INK} strokeWidth="3" strokeLinejoin="round" />
  }
  if (mood === 'thinking') {
    return <path d="M93 114 Q100 110 107 114" fill="none" stroke={INK} strokeWidth="3" strokeLinecap="round" />
  }
  return (
    <path
      d="M100 107 L100 111 M100 111 Q94 117 89 112 M100 111 Q106 117 111 112"
      fill="none"
      stroke={INK}
      strokeWidth="3"
      strokeLinecap="round"
    />
  )
}

function ThoughtBubble() {
  return (
    <motion.g initial={{ opacity: 0, scale: 0.6 }} animate={{ opacity: 1, scale: 1 }} exit={{ opacity: 0 }}>
      <circle cx="146" cy="52" r="3" fill="#fff" stroke={INK} strokeWidth="2" />
      <circle cx="154" cy="43" r="4.5" fill="#fff" stroke={INK} strokeWidth="2" />
      <ellipse cx="171" cy="24" rx="22" ry="15" fill="#fff" stroke={INK} strokeWidth="2.5" />
      {[0, 1, 2].map((i) => (
        <motion.circle
          key={i}
          cx={161 + i * 10}
          cy="24"
          r="3"
          fill={INK}
          animate={{ opacity: [0.2, 1, 0.2] }}
          transition={{ duration: 1.2, repeat: Infinity, delay: i * 0.25 }}
        />
      ))}
    </motion.g>
  )
}

function Hearts() {
  return (
    <motion.g exit={{ opacity: 0 }}>
      <g transform="translate(30 70)">
        <motion.text
          fontSize="24"
          textAnchor="middle"
          initial={{ y: 0, opacity: 0 }}
          animate={{ y: -34, opacity: [0, 1, 0] }}
          transition={{ duration: 1.4, repeat: 1 }}
        >
          💖
        </motion.text>
      </g>
      <g transform="translate(172 66)">
        <motion.text
          fontSize="20"
          textAnchor="middle"
          initial={{ y: 0, opacity: 0 }}
          animate={{ y: -30, opacity: [0, 1, 0] }}
          transition={{ duration: 1.4, repeat: 1, delay: 0.3 }}
        >
          ✨
        </motion.text>
      </g>
    </motion.g>
  )
}

function Bulb() {
  return (
    <g transform="translate(166 34)">
      <motion.text
        fontSize="28"
        textAnchor="middle"
        initial={{ scale: 0, opacity: 0 }}
        animate={{ scale: [0, 1.25, 1], opacity: 1 }}
        exit={{ opacity: 0 }}
        transition={{ duration: 0.5 }}
      >
        💡
      </motion.text>
    </g>
  )
}

/** Котя: mood = idle | thinking | happy | tip */
export default function Kotya({ mood = 'idle', size = 130 }) {
  const happy = mood === 'happy'
  const thinking = mood === 'thinking'

  return (
    <motion.div
      style={{ width: size, height: size, flexShrink: 0 }}
      animate={happy ? { y: [0, -12, 0] } : { y: [0, -3, 0] }}
      transition={
        happy
          ? { duration: 0.55, repeat: 3 }
          : { duration: 3.2, repeat: Infinity, ease: 'easeInOut' }
      }
    >
      <svg viewBox="0 0 200 200" width="100%" height="100%" role="img" aria-label="Котя" style={{ overflow: 'visible' }}>
        {/* хвіст */}
        <motion.g
          style={{ originX: 0, originY: 1 }}
          animate={happy ? { rotate: [0, 16, -4, 16, 0] } : { rotate: [0, 5, 0] }}
          transition={happy ? { duration: 0.7, repeat: 3 } : { duration: 3, repeat: Infinity, ease: 'easeInOut' }}
        >
          <path d="M138 168 C182 170 188 118 164 104" fill="none" stroke={INK} strokeWidth="22" strokeLinecap="round" />
          <path d="M138 168 C182 170 188 118 164 104" fill="none" stroke={FUR} strokeWidth="14" strokeLinecap="round" />
        </motion.g>

        {/* тіло */}
        <ellipse cx="100" cy="158" rx="42" ry="34" fill={FUR} stroke={INK} strokeWidth="4" />
        <ellipse cx="100" cy="168" rx="24" ry="20" fill={FUR_LIGHT} />
        <ellipse cx="80" cy="188" rx="13" ry="8" fill={FUR_LIGHT} stroke={INK} strokeWidth="3.5" />
        <ellipse cx="120" cy="188" rx="13" ry="8" fill={FUR_LIGHT} stroke={INK} strokeWidth="3.5" />

        {/* голова */}
        <motion.g
          style={{ originX: 0.5, originY: 1 }}
          animate={{ rotate: thinking ? -7 : 0 }}
          transition={{ type: 'spring', stiffness: 120, damping: 12 }}
        >
          <polygon points="54,70 56,26 90,52" fill={FUR} stroke={INK} strokeWidth="4" strokeLinejoin="round" />
          <polygon points="62,60 63,40 78,52" fill={PINK} />
          <motion.g
            style={{ originX: 0.5, originY: 1 }}
            animate={{ rotate: [0, 0, 0, -9, 0, 0] }}
            transition={{ duration: 6, repeat: Infinity }}
          >
            <polygon points="146,70 144,26 110,52" fill={FUR} stroke={INK} strokeWidth="4" strokeLinejoin="round" />
            <polygon points="138,60 137,40 122,52" fill={PINK} />
          </motion.g>

          <ellipse cx="100" cy="94" rx="50" ry="42" fill={FUR} stroke={INK} strokeWidth="4" />
          <g stroke="#e08a3c" strokeWidth="4" strokeLinecap="round">
            <path d="M100 54 L100 65" />
            <path d="M87 57 L90 66" />
            <path d="M113 57 L110 66" />
          </g>
          <ellipse cx="100" cy="106" rx="17" ry="11" fill={FUR_LIGHT} />
          <circle cx="66" cy="104" r="7" fill={PINK} opacity={happy ? 0.95 : 0.5} />
          <circle cx="134" cy="104" r="7" fill={PINK} opacity={happy ? 0.95 : 0.5} />

          <Eyes mood={mood} />
          {thinking && (
            <path d="M112 78 L130 74" stroke={INK} strokeWidth="3.5" strokeLinecap="round" fill="none" />
          )}
          <path d="M95 99 L105 99 L100 105 Z" fill={PINK} stroke={INK} strokeWidth="2.5" strokeLinejoin="round" />
          <Mouth mood={mood} />

          <g stroke={INK} strokeWidth="2.5" strokeLinecap="round">
            <path d="M62 106 L36 100" />
            <path d="M62 113 L36 116" />
            <path d="M138 106 L164 100" />
            <path d="M138 113 L164 116" />
          </g>
        </motion.g>

        <AnimatePresence>
          {thinking && <ThoughtBubble key="think" />}
          {happy && <Hearts key="hearts" />}
          {mood === 'tip' && <Bulb key="bulb" />}
        </AnimatePresence>
      </svg>
    </motion.div>
  )
}
