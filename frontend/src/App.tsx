import { useState, useEffect, useRef, useCallback } from 'react'
import { v4 as uuidv4 } from 'uuid'

interface Msg { id: string; role: 'user' | 'bot'; content: string; time: Date }

const QUICK = [
  { label: '📋 Full Menu',    text: 'Show me the full menu' },
  { label: '☕ Hot Drinks',   text: 'What hot drinks do you have?' },
  { label: '🧊 Cold Drinks',  text: 'Show me cold drinks' },
  { label: '🥐 Food',         text: 'What food items are available?' },
  { label: '📦 My Orders',    text: 'Check my order status' },
  { label: '🧾 Get Bill',     text: 'I need my bill' },
]

function fmt(d: Date) { return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) }

function Typing() {
  return (
    <div className="flex items-end gap-2 fade-up">
      <div className="w-8 h-8 rounded-full bg-caramel flex items-center justify-center text-sm">☕</div>
      <div className="bg-roast border border-caramel/20 rounded-2xl rounded-bl-sm px-4 py-3">
        <div className="flex gap-1.5 h-4 items-center">
          <span className="dot w-2 h-2 rounded-full bg-caramel block"/>
          <span className="dot w-2 h-2 rounded-full bg-caramel block"/>
          <span className="dot w-2 h-2 rounded-full bg-caramel block"/>
        </div>
      </div>
    </div>
  )
}

function Bubble({ m }: { m: Msg }) {
  const bot = m.role === 'bot'
  return (
    <div className={`flex items-end gap-2 fade-up ${bot ? '' : 'flex-row-reverse'}`}>
      {bot && <div className="w-8 h-8 rounded-full bg-caramel flex items-center justify-center text-sm flex-shrink-0">☕</div>}
      <div className={`max-w-[78%] ${bot ? '' : 'flex flex-col items-end'}`}>
        <div className={`px-4 py-3 rounded-2xl text-sm ${bot
          ? 'bg-roast border border-caramel/20 rounded-bl-sm text-cream'
          : 'bg-caramel rounded-br-sm text-espresso font-medium'}`}>
          <div className="msg">{m.content}</div>
        </div>
        <span className="text-xs text-caramel/40 mt-1 px-1">{fmt(m.time)}</span>
      </div>
    </div>
  )
}

export default function App() {
  const [msgs, setMsgs]         = useState<Msg[]>([])
  const [input, setInput]       = useState('')
  const [typing, setTyping]     = useState(false)
  const [connected, setConn]    = useState(false)
  const wsRef                   = useRef<WebSocket | null>(null)
  const bottomRef               = useRef<HTMLDivElement>(null)
  const taRef                   = useRef<HTMLTextAreaElement>(null)

  const [sessionId] = useState(() => {
    const k = 'coffee_sid'
    return localStorage.getItem(k) ?? (() => { const id = uuidv4(); localStorage.setItem(k, id); return id })()
  })

  useEffect(() => { bottomRef.current?.scrollIntoView({ behavior: 'smooth' }) }, [msgs, typing])

  const connect = useCallback(() => {
    const ws = new WebSocket(`ws://localhost:8000/ws/${sessionId}`)
    ws.onopen    = () => setConn(true)
    ws.onclose   = () => { setConn(false); setTimeout(connect, 3000) }
    ws.onerror   = () => setConn(false)
    ws.onmessage = (e) => {
      const d = JSON.parse(e.data)
      if (d.type === 'typing') { setTyping(true); return }
      if (d.type === 'bot') {
        setTyping(false)
        setMsgs(p => [...p, { id: uuidv4(), role: 'bot', content: d.content, time: new Date() }])
      }
    }
    wsRef.current = ws
  }, [sessionId])

  useEffect(() => { connect(); return () => wsRef.current?.close() }, [connect])

  const send = useCallback((text: string) => {
    const t = text.trim()
    if (!t || !wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) return
    setMsgs(p => [...p, { id: uuidv4(), role: 'user', content: t, time: new Date() }])
    wsRef.current.send(JSON.stringify({ content: t }))
    setInput('')
  }, [])

  const onKey = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send(input) }
  }

  return (
    <div className="min-h-screen flex items-center justify-center p-4"
      style={{ background: 'radial-gradient(ellipse at 30% 20%, #3B1F0A, #1C0A00)' }}>

      <div className="w-full max-w-2xl flex flex-col rounded-3xl overflow-hidden shadow-2xl"
        style={{ height: '92vh', border: '1px solid rgba(198,139,89,.2)', background: '#1C0A00' }}>

        {/* Header */}
        <div className="px-6 py-4 flex items-center gap-4 flex-shrink-0"
          style={{ background: 'linear-gradient(135deg,#3B1F0A,#2A1205)', borderBottom: '1px solid rgba(198,139,89,.2)' }}>
          <div className="relative">
            <div className="w-11 h-11 rounded-2xl bg-caramel flex items-center justify-center text-xl">☕</div>
            <div className={`absolute -bottom-0.5 -right-0.5 w-3 h-3 rounded-full border-2 border-espresso ${connected ? 'bg-green-400' : 'bg-red-400'}`}/>
          </div>
          <div>
            <h1 className="font-display text-lg font-semibold text-cream">Barista Bot</h1>
            <p className="text-xs text-caramel/60">{connected ? 'Online · Ready to take your order' : 'Connecting…'}</p>
          </div>
          <div className="ml-auto text-right hidden sm:block">
            <p className="font-display text-sm italic text-caramel/50">Brew & Chat</p>
          </div>
        </div>

        {/* Quick actions — show only when no messages */}
        {msgs.length === 0 && (
          <div className="px-4 py-3 flex flex-wrap gap-2 flex-shrink-0"
            style={{ borderBottom: '1px solid rgba(198,139,89,.1)' }}>
            {QUICK.map(q => (
              <button key={q.label} onClick={() => send(q.text)}
                className="text-xs px-3 py-1.5 rounded-full transition-all hover:scale-105 active:scale-95"
                style={{ background: 'rgba(198,139,89,.1)', border: '1px solid rgba(198,139,89,.3)', color: '#C68B59' }}>
                {q.label}
              </button>
            ))}
          </div>
        )}

        {/* Messages */}
        <div className="flex-1 overflow-y-auto px-4 py-4 space-y-4">
          {msgs.length === 0 && !typing && (
            <div className="flex flex-col items-center justify-center h-full gap-3 opacity-40">
              <div className="text-5xl">☕</div>
              <p className="font-display text-xl text-caramel">Welcome!</p>
              <p className="text-sm text-cream/60 text-center max-w-xs">Tap a quick action above or type to get started.</p>
            </div>
          )}
          {msgs.map(m => <Bubble key={m.id} m={m} />)}
          {typing && <Typing />}
          <div ref={bottomRef}/>
        </div>

        {/* Input */}
        <div className="px-4 py-4 flex-shrink-0"
          style={{ borderTop: '1px solid rgba(198,139,89,.15)' }}>
          <div className="flex gap-3 items-end">
            <textarea ref={taRef} value={input} rows={1}
              onChange={e => setInput(e.target.value)}
              onKeyDown={onKey}
              onInput={e => {
                const el = e.target as HTMLTextAreaElement
                el.style.height = 'auto'
                el.style.height = Math.min(el.scrollHeight, 120) + 'px'
              }}
              placeholder="Order a coffee, ask about the menu…"
              className="flex-1 resize-none rounded-2xl px-4 py-3 text-sm outline-none"
              style={{ background: '#2A1205', border: '1px solid rgba(198,139,89,.25)', color: '#F5ECD7', maxHeight: 120 }}
            />
            <button onClick={() => send(input)}
              disabled={!input.trim() || !connected}
              className="w-11 h-11 rounded-2xl flex items-center justify-center transition-all hover:scale-105 active:scale-95 disabled:opacity-40 flex-shrink-0"
              style={{ background: '#C68B59' }}>
              <svg width="17" height="17" viewBox="0 0 24 24" fill="none"
                stroke="#1C0A00" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                <line x1="22" y1="2" x2="11" y2="13"/>
                <polygon points="22 2 15 22 11 13 2 9 22 2"/>
              </svg>
            </button>
          </div>
          <p className="text-center text-xs mt-2" style={{ color: 'rgba(198,139,89,.3)' }}>
            Enter to send · Shift+Enter for new line
          </p>
        </div>
      </div>
    </div>
  )
}
