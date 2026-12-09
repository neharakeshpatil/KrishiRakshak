import { useEffect, useState } from 'react'
import { createPortal } from 'react-dom'
import FarmerPortal from './FarmerPortal'
import './FarmerDrawer.css'

export default function FarmerDrawer({ result, imageFile }) {
  const [open, setOpen] = useState(false)

  useEffect(() => {
    if (!open) return undefined
    const onKey = (event) => { if (event.key === 'Escape') setOpen(false) }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [open])

  return (
    <>
      <button type="button" className="farmer-nav-button" onClick={() => setOpen(true)}>Farmer account</button>
      {createPortal(
        <>
          {result && !open && (
            <button type="button" className="farmer-save-prompt" onClick={() => setOpen(true)}>Save this result</button>
          )}
          {open && <div className="farmer-backdrop" onClick={() => setOpen(false)} />}
          {/* Stays mounted while hidden, so the selected animal is remembered. */}
          <aside
            className="farmer-drawer"
            hidden={!open}
            aria-label="Farmer account"
            onClick={(event) => { if (event.target.closest('a[href="#knowledge"]')) setOpen(false) }}
          >
            <button type="button" className="farmer-close" onClick={() => setOpen(false)}>Close</button>
            <FarmerPortal result={result} imageFile={imageFile} />
          </aside>
        </>,
        document.body,
      )}
    </>
  )
}
