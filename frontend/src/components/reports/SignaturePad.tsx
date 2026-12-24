import { Eraser } from 'lucide-react'
import { useEffect, useImperativeHandle, useRef, useState, type Ref } from 'react'

import { Button } from '@/components/ui/button'

export interface SignaturePadHandle {
  /** PNG data URL of the drawing, or null when nothing was drawn. */
  toPng: () => string | null
  clear: () => void
}

/** Draw a signature with a finger, pen or mouse. */
export function SignaturePad({ ref, onChange }: { ref: Ref<SignaturePadHandle>; onChange?: (drawn: boolean) => void }) {
  const canvas = useRef<HTMLCanvasElement>(null)
  const drawing = useRef(false)
  const [drawn, setDrawn] = useState(false)

  useEffect(() => {
    const c = canvas.current
    if (!c) return
    // Sharp lines on high-density screens, but small enough to upload (max 2 x).
    const ratio = Math.min(window.devicePixelRatio || 1, 2)
    c.width = c.offsetWidth * ratio
    c.height = c.offsetHeight * ratio
    const ctx = c.getContext('2d')!
    ctx.scale(ratio, ratio)
    ctx.lineWidth = 2.5
    ctx.lineCap = 'round'
    ctx.lineJoin = 'round'
    ctx.strokeStyle = '#1b2330'
  }, [])

  function point(e: React.PointerEvent<HTMLCanvasElement>) {
    const r = e.currentTarget.getBoundingClientRect()
    return [e.clientX - r.left, e.clientY - r.top] as const
  }

  function start(e: React.PointerEvent<HTMLCanvasElement>) {
    e.currentTarget.setPointerCapture(e.pointerId)
    drawing.current = true
    const ctx = e.currentTarget.getContext('2d')!
    const [x, y] = point(e)
    ctx.beginPath()
    ctx.moveTo(x, y)
    ctx.lineTo(x + 0.1, y + 0.1)
    ctx.stroke()
    if (!drawn) {
      setDrawn(true)
      onChange?.(true)
    }
  }

  function move(e: React.PointerEvent<HTMLCanvasElement>) {
    if (!drawing.current) return
    const ctx = e.currentTarget.getContext('2d')!
    const [x, y] = point(e)
    ctx.lineTo(x, y)
    ctx.stroke()
  }

  function clear() {
    const c = canvas.current
    if (!c) return
    c.getContext('2d')!.clearRect(0, 0, c.width, c.height)
    setDrawn(false)
    onChange?.(false)
  }

  useImperativeHandle(ref, () => ({
    toPng: () => (drawn && canvas.current ? canvas.current.toDataURL('image/png') : null),
    clear,
  }))

  return (
    <div>
      <div className="relative">
        <canvas
          ref={canvas}
          aria-label="Signature pad: draw your signature"
          className="h-36 w-full touch-none rounded-xl border-2 border-dashed bg-white"
          onPointerDown={start}
          onPointerMove={move}
          onPointerUp={() => (drawing.current = false)}
          onPointerCancel={() => (drawing.current = false)}
        />
        {!drawn && (
          <span className="pointer-events-none absolute inset-0 flex items-center justify-center text-sm text-muted-foreground">
            Draw your signature here (optional)
          </span>
        )}
      </div>
      {drawn && (
        <Button type="button" variant="ghost" size="sm" className="mt-1" onClick={clear}>
          <Eraser />
          Clear
        </Button>
      )}
    </div>
  )
}
