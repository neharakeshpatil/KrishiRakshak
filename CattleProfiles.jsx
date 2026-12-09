import axios from 'axios'
import { useEffect, useState } from 'react'
import './CattleProfiles.css'

const API = 'http://localhost:5000/cattle'
const EMPTY = { name: '', type: 'Cow', age: '', breed: '', gender: 'Female', photo: '' }

// Shrinks the chosen photo so it stays small in the database.
async function shrinkPhoto(file) {
  const bitmap = await createImageBitmap(file)
  const scale = Math.min(1, 480 / Math.max(bitmap.width, bitmap.height))
  const canvas = document.createElement('canvas')
  canvas.width = Math.round(bitmap.width * scale)
  canvas.height = Math.round(bitmap.height * scale)
  canvas.getContext('2d').drawImage(bitmap, 0, 0, canvas.width, canvas.height)
  return canvas.toDataURL('image/jpeg', 0.8)
}

const STAGE_RANK = { none: 0, early: 1, moderate: 2, severe: 3 }

// Compares predicted stages only; confidence is not a measure of health.
function compare(latest, previous) {
  const now = STAGE_RANK[latest.stage.toLowerCase()]
  const before = STAGE_RANK[previous.stage.toLowerCase()]
  const healthy = (a) => a.disease.toLowerCase() === 'healthy'
  if (now === undefined || before === undefined) return 'Cannot compare: a stage is unknown.'
  if (healthy(latest) && healthy(previous)) return 'Predicted healthy both times.'
  if (healthy(latest)) return 'Possible improvement: now predicted healthy.'
  if (healthy(previous)) return `New concern: ${latest.disease} is now predicted.`
  if (latest.disease !== previous.disease) return 'Cannot compare: a different disease was predicted.'
  if (now < before) return 'Possible improvement: the predicted stage is lower.'
  if (now > before) return 'Possible worsening: the predicted stage is higher.'
  return 'No change in the predicted stage.'
}

export function StageBadge({ stage }) {
  return <span className={`kr-badge kr-${stage.toLowerCase()}`}>{stage.toLowerCase() === 'none' ? 'Healthy' : stage}</span>
}

export const shortDate = (text) => new Date(text.replace(' ', 'T'))
  .toLocaleString('en-IN', { day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' })

function Progress({ history }) {
  if (history.length === 0) return <p className="kr-muted">No saved assessments.</p>
  const verdict = history.length > 1 ? compare(history[0], history[1]) : 'Save one more result to compare.'
  const tone = verdict.startsWith('Possible improvement') ? 'good'
    : /^(Possible worsening|New concern)/.test(verdict) ? 'bad' : 'neutral'
  const pair = history.length > 1 ? [['Before', history[1]], ['Latest', history[0]]] : [['Latest', history[0]]]
  return (
    <div>
      <p className={`kr-verdict kr-${tone}`}>{verdict}</p>
      <div className="kr-pair">
        {pair.map(([label, a]) => (
          <figure key={a.id}>
            {a.photo ? <img src={a.photo} alt={`${label} assessment`} /> : <div className="kr-nophoto">No photo saved</div>}
            <figcaption><strong>{label}</strong> · {shortDate(a.created_at)}<br />{a.disease} <StageBadge stage={a.stage} /></figcaption>
          </figure>
        ))}
      </div>
      <h4>Timeline</h4>
      <ol className="kr-timeline">
        {history.map((a) => (
          <li key={a.id}><span>{shortDate(a.created_at)}</span><span>{a.disease}</span><StageBadge stage={a.stage} /></li>
        ))}
      </ol>
      <p className="kr-muted">These are AI predictions from photos. Ask a veterinarian to confirm any change.</p>
    </div>
  )
}

export default function CattleProfiles({ result, imageFile }) {
  const [cattle, setCattle] = useState([])
  const [selectedId, setSelectedId] = useState(null)
  const [history, setHistory] = useState([])
  const [form, setForm] = useState(EMPTY)
  const [editingId, setEditingId] = useState(null)
  const [message, setMessage] = useState('')
  const [savedResult, setSavedResult] = useState(null)
  const selected = cattle.find((c) => c.id === selectedId)

  const fail = (error) => setMessage(error.response?.data?.error || 'Could not reach the backend.')
  const load = () => axios.get(API).then((r) => setCattle(r.data)).catch(fail)

  useEffect(() => { load() }, [])

  const select = async (id) => {
    setSelectedId(id)
    setHistory([])
    setSavedResult(null)
    setMessage('')
    try {
      setHistory((await axios.get(`${API}/${id}/assessments`)).data)
    } catch (error) { fail(error) }
  }

  const resetForm = () => { setForm(EMPTY); setEditingId(null) }
  const change = (key) => (event) => setForm({ ...form, [key]: event.target.value })

  const submit = async (event) => {
    event.preventDefault()
    try {
      if (editingId) await axios.put(`${API}/${editingId}`, form)
      else await axios.post(API, form)
      resetForm()
      setMessage('Profile saved.')
      await load()
    } catch (error) { fail(error) }
  }

  const remove = async (animal) => {
    if (!window.confirm(`Delete ${animal.name} and its assessment history?`)) return
    try {
      await axios.delete(`${API}/${animal.id}`)
      if (selectedId === animal.id) setSelectedId(null)
      if (editingId === animal.id) resetForm()
      await load()
    } catch (error) { fail(error) }
  }

  const saveAssessment = async () => {
    const current = result
    try {
      const photo = imageFile ? await shrinkPhoto(imageFile).catch(() => '') : ''
      await axios.post(`${API}/${selectedId}/assessments`, { ...current, photo })
      await select(selectedId)
      setSavedResult(current)
      setMessage('Assessment saved.')
    } catch (error) { fail(error) }
  }

  const pickPhoto = async (event) => {
    const file = event.target.files?.[0]
    if (!file) return
    try {
      const photo = await shrinkPhoto(file)
      setForm((f) => ({ ...f, photo }))
    } catch { setMessage('That photo could not be read.') }
  }

  return (
    <section id="cattle" className="cattle ebdre-card">
      <h2>My cattle</h2>
      {message && <p role="status" className="cattle-message">{message}</p>}


      {cattle.length === 0 && <p>No cattle added yet.</p>}
      <div className="cattle-list">
        {cattle.map((animal) => (
          <article key={animal.id} className={`cattle-card ${animal.id === selectedId ? 'selected' : ''}`}>
            {animal.photo && <img src={animal.photo} alt={animal.name} />}
            <div>
              <h3>{animal.name}</h3>
              <p>{animal.type} · {animal.gender}{animal.age != null && ` · ${animal.age} years`}{animal.breed && ` · ${animal.breed}`}</p>
              <div className="cattle-actions">
                <button type="button" onClick={() => select(animal.id)}>Select</button>
                <button type="button" onClick={() => { setEditingId(animal.id); setForm({ ...animal, age: animal.age ?? '', breed: animal.breed ?? '', photo: animal.photo ?? '' }) }}>Edit</button>
                <button type="button" onClick={() => remove(animal)}>Delete</button>
              </div>
            </div>
          </article>
        ))}
      </div>

      <details className="kr-add" open={editingId !== null || undefined}>
        <summary>{editingId ? 'Edit profile' : '+ Add cattle'}</summary>
      <form className="cattle-form" onSubmit={submit}>
        <label>Name<input required maxLength={60} value={form.name} onChange={change('name')} /></label>
        <label>Type<select value={form.type} onChange={change('type')}><option>Cow</option><option>Buffalo</option></select></label>
        <label>Age (years)<input type="number" min="0" max="40" step="0.1" value={form.age} onChange={change('age')} /></label>
        <label>Breed<input maxLength={60} value={form.breed} onChange={change('breed')} /></label>
        <label>Gender<select value={form.gender} onChange={change('gender')}><option>Female</option><option>Male</option></select></label>
        <label>Photo<input key={`${editingId}-${form.photo ? 1 : 0}`} type="file" accept="image/*" onChange={pickPhoto} /></label>
        <div className="cattle-actions">
          <button type="submit">{editingId ? 'Save changes' : 'Add cattle'}</button>
          {editingId && <button type="button" onClick={resetForm}>Cancel</button>}
        </div>
      </form>
      </details>

      {selected && (
        <div>
          <h3>Progress: {selected.name}</h3>
          {result ? (
            <div className="cattle-actions">
              <button type="button" onClick={saveAssessment} disabled={savedResult === result}>
                Save current result ({result.disease}, {result.stage}) to {selected.name}
              </button>
            </div>
          ) : <p>Run an image assessment to save a result for {selected.name}.</p>}
          <Progress history={history} />
        </div>
      )}
    </section>
  )
}
