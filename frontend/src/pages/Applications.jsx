import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { fetchApplications, updateApplicationStatus } from '../services/api'
import { Send, Building2, ChevronDown } from 'lucide-react'
import clsx from 'clsx'

const statusOptions = [
  { value: 'sent',      label: 'Envoyé',           color: 'badge-blue'   },
  { value: 'viewed',    label: 'Vu',                color: 'badge-purple' },
  { value: 'replied',   label: 'Répondu',           color: 'badge-yellow' },
  { value: 'interview', label: 'Entretien',         color: 'badge-green'  },
  { value: 'rejected',  label: 'Refusé',            color: 'badge-red'    },
  { value: 'accepted',  label: 'Accepté 🎉',        color: 'badge-green'  },
  { value: 'archived',  label: 'Archivé',           color: 'badge-gray'   },
]

function StatusBadge({ status }) {
  const opt = statusOptions.find(o => o.value === status)
  return <span className={opt?.color || 'badge-gray'}>{opt?.label || status}</span>
}

export default function Applications() {
  const qc = useQueryClient()

  const { data: apps, isLoading } = useQuery({
    queryKey: ['applications'],
    queryFn: fetchApplications,
  })

  const { mutate: updateStatus } = useMutation({
    mutationFn: ({ id, status }) => updateApplicationStatus(id, { status }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['applications'] }),
  })

  return (
    <div className="p-8 max-w-6xl mx-auto">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
          <Send className="w-6 h-6 text-brand-600" />
          Candidatures
        </h1>
        <p className="text-gray-500 mt-1">Suivi de toutes vos candidatures envoyées.</p>
      </div>

      <div className="space-y-3">
        {isLoading ? (
          [...Array(4)].map((_, i) => (
            <div key={i} className="card p-4 animate-pulse">
              <div className="h-4 bg-gray-200 rounded w-1/2 mb-2" />
              <div className="h-3 bg-gray-200 rounded w-1/3" />
            </div>
          ))
        ) : apps?.length === 0 ? (
          <div className="card p-12 text-center">
            <Send className="w-10 h-10 text-gray-300 mx-auto mb-3" />
            <p className="text-gray-500">Aucune candidature envoyée pour l'instant.</p>
          </div>
        ) : (
          apps?.map((app) => (
            <div key={app.id} className="card p-4">
              <div className="flex items-center justify-between gap-4">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2">
                    <span className="font-semibold text-gray-900 truncate">
                      {app.job?.title || `Candidature #${app.id}`}
                    </span>
                    <StatusBadge status={app.status} />
                  </div>
                  <p className="text-sm text-gray-500 mt-0.5 flex items-center gap-1">
                    {app.job?.company && <><Building2 className="w-3 h-3" />{app.job.company} · </>}
                    {app.sent_at && `Envoyé le ${new Date(app.sent_at).toLocaleDateString('fr-FR')}`}
                  </p>
                  {app.notes && <p className="text-xs text-gray-400 mt-1 italic">{app.notes}</p>}
                </div>

                {/* Changement de statut */}
                {app.status !== 'archived' && (
                  <select
                    className="text-sm border border-gray-300 rounded-lg px-2 py-1.5 focus:outline-none focus:ring-2 focus:ring-brand-500"
                    value={app.status}
                    onChange={(e) => updateStatus({ id: app.id, status: e.target.value })}
                  >
                    {statusOptions.map(o => (
                      <option key={o.value} value={o.value}>{o.label}</option>
                    ))}
                  </select>
                )}
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  )
}
