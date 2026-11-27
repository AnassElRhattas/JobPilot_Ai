import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { fetchSources, updateSource, createSource } from '../services/api'
import { Plug, CheckCircle2, XCircle, RefreshCw } from 'lucide-react'
import { useState } from 'react'

const SOURCE_TYPES = [
  { type: 'france_travail', label: 'France Travail', description: 'API officielle Pôle Emploi' },
  { type: 'adzuna',         label: 'Adzuna',         description: "Moteur de recherche d'emploi" },
  { type: 'jooble',         label: 'Jooble',         description: 'Agrégateur international' },
]

export default function Sources() {
  const qc = useQueryClient()
  const [adding, setAdding] = useState(false)
  const [newType, setNewType] = useState('france_travail')

  const { data: sources, isLoading } = useQuery({
    queryKey: ['sources'],
    queryFn: fetchSources,
  })

  const { mutate: toggle } = useMutation({
    mutationFn: ({ id, is_active }) => updateSource(id, { is_active }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['sources'] }),
  })

  const { mutate: add } = useMutation({
    mutationFn: (data) => createSource(data),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['sources'] }); setAdding(false) },
  })

  const activatedTypes = new Set(sources?.map(s => s.api_type))

  return (
    <div className="p-8 max-w-4xl mx-auto">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
            <Plug className="w-6 h-6 text-brand-600" />
            Sources d'offres
          </h1>
          <p className="text-gray-500 mt-1">Connecteurs API pour la recherche automatique.</p>
        </div>
        <button className="btn-primary" onClick={() => setAdding(true)}>
          Ajouter une source
        </button>
      </div>

      {/* Sources configurées */}
      <div className="space-y-3 mb-8">
        {isLoading ? (
          [...Array(2)].map((_, i) => (
            <div key={i} className="card p-4 animate-pulse">
              <div className="h-4 bg-gray-200 rounded w-1/3 mb-2" />
              <div className="h-3 bg-gray-200 rounded w-1/4" />
            </div>
          ))
        ) : sources?.length === 0 ? (
          <div className="card p-10 text-center">
            <Plug className="w-10 h-10 text-gray-300 mx-auto mb-3" />
            <p className="text-gray-500">Aucune source configurée.</p>
          </div>
        ) : (
          sources?.map((source) => (
            <div key={source.id} className="card p-4">
              <div className="flex items-center justify-between">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-semibold text-gray-900">{source.name}</span>
                    {source.is_active
                      ? <span className="badge-green">Actif</span>
                      : <span className="badge-gray">Inactif</span>
                    }
                  </div>
                  <p className="text-xs text-gray-500 mt-1">
                    Type : {source.api_type}
                    {source.last_run_at && ` · Dernier run : ${new Date(source.last_run_at).toLocaleString('fr-FR')}`}
                    {source.total_jobs_fetched > 0 && ` · ${source.total_jobs_fetched} offres récupérées`}
                  </p>
                  {source.last_run_status === 'error' && source.error_message && (
                    <p className="text-xs text-red-500 mt-1">{source.error_message}</p>
                  )}
                </div>
                <button
                  className={source.is_active ? 'btn-secondary' : 'btn-primary'}
                  onClick={() => toggle({ id: source.id, is_active: !source.is_active })}
                >
                  {source.is_active ? <XCircle className="w-4 h-4" /> : <CheckCircle2 className="w-4 h-4" />}
                  {source.is_active ? 'Désactiver' : 'Activer'}
                </button>
              </div>
            </div>
          ))
        )}
      </div>

      {/* Ajouter une source */}
      {adding && (
        <div className="card p-6">
          <h2 className="text-base font-semibold text-gray-900 mb-4">Ajouter une source</h2>
          <div className="space-y-3 mb-4">
            {SOURCE_TYPES.filter(t => !activatedTypes.has(t.type)).map((t) => (
              <label key={t.type} className={`flex items-start gap-3 p-3 rounded-lg border cursor-pointer transition-colors ${newType === t.type ? 'border-brand-500 bg-brand-50' : 'border-gray-200 hover:border-gray-300'}`}>
                <input
                  type="radio"
                  name="source_type"
                  value={t.type}
                  checked={newType === t.type}
                  onChange={() => setNewType(t.type)}
                  className="mt-0.5"
                />
                <div>
                  <p className="text-sm font-medium text-gray-900">{t.label}</p>
                  <p className="text-xs text-gray-500">{t.description}</p>
                </div>
              </label>
            ))}
          </div>
          <div className="flex gap-2">
            <button
              className="btn-primary"
              onClick={() => add({
                name: SOURCE_TYPES.find(t => t.type === newType)?.label || newType,
                api_type: newType,
                is_active: true,
              })}
            >
              Confirmer
            </button>
            <button className="btn-secondary" onClick={() => setAdding(false)}>Annuler</button>
          </div>
        </div>
      )}
    </div>
  )
}
