import axios from 'axios'
import { useEffect, useState } from 'react'
import CattleProfiles, { shortDate, StageBadge } from './CattleProfiles'
import './CattleProfiles.css'

const API = 'http://localhost:5000'
const KEY = 'kr-token'

function setAuth(token) {
  if (token) {
    sessionStorage.setItem(KEY, token)
    axios.defaults.headers.common.Authorization = `Bearer ${token}`
  } else {
    sessionStorage.removeItem(KEY)
    delete axios.defaults.headers.common.Authorization
  }
}

function VetFinder({ village }) {
  const [place, setPlace] = useState(village || '')
  const [message, setMessage] = useState('')
  const open = (query) => window.open(
    `https://www.google.com/maps/search/${encodeURIComponent(query)}`, '_blank', 'noopener,noreferrer')

  const nearMe = () => {
    if (!navigator.geolocation) return setMessage('Location is not available. Type your village instead.')
    setMessage('Finding your location…')
    navigator.geolocation.getCurrentPosition(
      ({ coords }) => {
        const url = `https://www.google.com/maps/search/veterinary+clinic/@${coords.latitude},${coords.longitude},13z`
        setMessage(<a href={url} target="_blank" rel="noreferrer">Open clinics near me in Google Maps</a>)
      },
      () => setMessage('Location was not shared. Type your village instead.'),
    )
  }

  return (
    <div id="vets">
      <h3>Find a veterinary clinic</h3>
      <form className="cattle-actions" onSubmit={(e) => { e.preventDefault(); open(`veterinary clinic near ${place}`) }}>
        <input required aria-label="Village or town" placeholder="Village or town" value={place} onChange={(e) => setPlace(e.target.value)} />
        <button type="submit">Search</button>
        <button type="button" onClick={nearMe}>Use my location</button>
      </form>
      {message && <p role="status">{message}</p>}
    </div>
  )
}

export default function FarmerPortal({ result, imageFile }) {
  const [token, setToken] = useState(() => {
    const saved = sessionStorage.getItem(KEY)
    if (saved) setAuth(saved)
    return saved
  })
  const [mode, setMode] = useState('login')
  const [form, setForm] = useState({ name: '', phone: '', village: '', password: '' })
  const [info, setInfo] = useState(null)
  const [message, setMessage] = useState('')

  const logout = () => { setAuth(null); setToken(null); setInfo(null); setMode('login') }
  const refresh = () => axios.get(`${API}/farmer/dashboard`)
    .then((r) => { setInfo(r.data); setMessage('') })
    .catch((error) => {
      if (error.response?.status === 401) logout()
      setMessage(error.response?.data?.error || 'Could not reach the backend.')
    })

  useEffect(() => { if (token) refresh() }, [token])

  const submit = async (event) => {
    event.preventDefault()
    try {
      const { data } = await axios.post(`${API}/auth/${mode}`, form)
      setAuth(data.token)
      setToken(data.token)
      setForm({ name: '', phone: '', village: '', password: '' })
      setMessage('')
    } catch (error) {
      setMessage(error.response?.data?.error || 'Could not reach the backend.')
    }
  }

  const field = (key, label, props) => (
    <label>{label}<input value={form[key]} onChange={(e) => setForm({ ...form, [key]: e.target.value })} {...props} /></label>
  )

  if (!token) {
    return (
      <section id="cattle" className="cattle ebdre-card">
        <h2>{mode === 'login' ? 'Farmer login' : 'Farmer registration'}</h2>
        {message && <p role="alert">{message}</p>}
        <form className="cattle-form" onSubmit={submit}>
          {mode === 'register' && field('name', 'Full name', { required: true, maxLength: 60 })}
          {field('phone', 'Phone number', { required: true, inputMode: 'numeric', pattern: '[0-9]{10}', maxLength: 10 })}
          {mode === 'register' && field('village', 'Village or town', { maxLength: 80 })}
          {field('password', 'Password', { required: true, type: 'password', minLength: 8, maxLength: 128 })}
          <div className="cattle-actions">
            <button type="submit">{mode === 'login' ? 'Log in' : 'Create account'}</button>
            <button type="button" onClick={() => { setMode(mode === 'login' ? 'register' : 'login'); setMessage('') }}>
              {mode === 'login' ? 'New farmer? Register' : 'Back to login'}
            </button>
          </div>
        </form>
      </section>
    )
  }

  return (
    <>
      <section className="cattle ebdre-card">
        <div className="kr-head">
          <div>
            <h2>{info ? info.name : 'Farmer dashboard'}</h2>
            {info && <p className="kr-muted">{info.phone}{info.village && ` · ${info.village}`}</p>}
          </div>
          <button type="button" onClick={logout}>Log out</button>
        </div>
        {message && <p role="alert">{message}</p>}
        {info && (
          <>
            <p className="kr-stat"><strong>{info.cattle_count}</strong> registered cattle</p>
            <div className="kr-head">
              <h3>Recent assessments</h3>
              <button type="button" onClick={refresh}>Refresh</button>
            </div>
            {info.recent.length === 0 && <p className="kr-muted">None saved yet.</p>}
            {info.recent.map((a) => (
              <article key={a.id} className="kr-item">
                <div className="kr-head">
                  <strong>{a.cattle_name} · {a.disease}</strong>
                  <StageBadge stage={a.stage} />
                </div>
                <p>{a.recommendation}</p>
                <small className="kr-muted">{shortDate(a.created_at)}</small>
              </article>
            ))}
          </>
        )}
        <a className="kr-link" href="#knowledge">Ask the assistant for advice →</a>
      </section>
      <CattleProfiles result={result} imageFile={imageFile} />
      <section className="cattle ebdre-card">
        <VetFinder key={info?.village} village={info?.village} />
      </section>
    </>
  )
}
