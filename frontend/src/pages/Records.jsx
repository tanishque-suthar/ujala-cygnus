import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import MainLayout from '../components/MainLayout'
import { fetchPatients } from '../api/client'

export default function Records() {
  const navigate = useNavigate()
  const [patients, setPatients] = useState([])
  const [loading, setLoading] = useState(true)
  const [loadError, setLoadError] = useState(null)

  useEffect(() => {
    fetchPatients()
      .then(setPatients)
      .catch(() => setLoadError('Failed to load records'))
      .finally(() => setLoading(false))
  }, [])

  function initials(name) {
    return name.split(' ').map(w => w[0]).join('').toUpperCase().slice(0, 2)
  }

  return (
    <MainLayout>
      <div className="mb-lg">
        <h2 className="text-2xl font-bold">Patients</h2>
        <p className="text-sm text-on-surface-variant">{patients.length} patient{patients.length !== 1 ? 's' : ''} registered</p>
      </div>

      {loadError && (
        <div className="w-full bg-error-container text-on-error-container text-sm px-md py-sm rounded-lg flex items-center gap-sm mb-lg">
          <span className="material-symbols-outlined text-[18px]">error</span>
          {loadError}
        </div>
      )}

      {loading ? (
        <div className="text-sm text-on-surface-variant p-lg">Loading…</div>
      ) : patients.length === 0 ? (
        <div className="text-sm text-on-surface-variant p-lg">
          No patients yet. Upload a scan to get started.
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-lg">
          {patients.map((p) => (
            <div
              key={p.id}
              onClick={() => navigate(`/patients/${p.id}`)}
              className="bg-white border border-outline-variant rounded-xl p-lg cursor-pointer hover:border-primary transition-all flex items-center gap-lg"
            >
              <div className="w-14 h-14 rounded-full bg-secondary-container flex items-center justify-center font-bold text-on-secondary-container text-lg shrink-0">
                {initials(p.name)}
              </div>
              <div className="min-w-0">
                <h4 className="font-semibold truncate">{p.name}</h4>
                <p className="text-sm text-on-surface-variant">
                  {p.record_count} document{p.record_count !== 1 ? 's' : ''}
                </p>
              </div>
            </div>
          ))}
        </div>
      )}
    </MainLayout>
  )
}
