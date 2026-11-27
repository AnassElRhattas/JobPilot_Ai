import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { fetchDrafts } from '../services/api'
import { Mail, ChevronRight, CheckCircle2, Clock, Send } from 'lucide-react'
import clsx from 'clsx'

function DraftStatusBadge({ status, validated }) {
  if (status === 'sent') return <span className="badge-green">Envoyé</span>
  if (status === 'validated' && validated) return <span className="badge-blue">Validé – prêt à envoyer</span>
  if (status === 'reviewed') return <span className="badge-yellow">Relu</span>
  return <span className="badge-gray">Brouillon</span>
}

export default function Emails() {
  const [statusFilter, setStatusFilter] = useState('')

  const { data: drafts, isLoading } = useQuery({
    queryKey: ['emails', statusFilter],
    queryFn: () => fetchDrafts({ status: statusFilter || undefined }),
  })

  const statuses = [
    { value: '', label: 'Tous' },
    { value: 'draft', label: 'Brouillons' },
    { value: 'validated', label: 'Validés' },
    { value: 'sent', label: 'Envoyés' },
  ]

  return (
    <div className="p-8 max-w-6xl mx-auto">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
            <Mail className="w-6 h-6 text-brand-600" />
            Emails de candidature
          </h1>
          <p className="text-gray-500 mt-1">Lisez, modifiez et validez avant d'envoyer.</p>
        </div>
      </div>

      {/* Alerte sécurité */}
      <div className="card p-4 mb-6 bg-amber-50 border-amber-200">
        <div className="flex items-start gap-3">
          <CheckCircle2 className="w-5 h-5 text-amber-600 flex-shrink-0 mt-0.5" />
          <div>
            <p className="text-sm font-semibold text-amber-800">Validation humaine obligatoire</p>
            <p className="text-xs text-amber-700 mt-0.5">
              Aucun email n'est envoyé automatiquement. Vous devez lire, éventuellement modifier,
              puis cliquer sur <strong>Valider et envoyer</strong> pour chaque candidature.
            </p>
          </div>
        </div>
      </div>

      {/* Filtres */}
      <div className="flex gap-2 mb-4">
        {statuses.map((s) => (
          <button
            key={s.value}
            className={clsx(
              'px-3 py-1.5 text-sm font-medium rounded-lg border transition-colors',
              statusFilter === s.value
                ? 'bg-brand-600 text-white border-brand-600'
                : 'bg-white text-gray-600 border-gray-300 hover:border-brand-400'
            )}
            onClick={() => setStatusFilter(s.value)}
          >
            {s.label}
          </button>
        ))}
      </div>

      {/* Liste */}
      <div className="space-y-3">
        {isLoading ? (
          [...Array(4)].map((_, i) => (
            <div key={i} className="card p-4 animate-pulse">
              <div className="h-4 bg-gray-200 rounded w-1/2 mb-2" />
              <div className="h-3 bg-gray-200 rounded w-1/3" />
            </div>
          ))
        ) : drafts?.length === 0 ? (
          <div className="card p-12 text-center">
            <Mail className="w-10 h-10 text-gray-300 mx-auto mb-3" />
            <p className="text-gray-500">Aucun email trouvé.</p>
            <p className="text-sm text-gray-400 mt-1">
              Les brouillons apparaissent ici après l'analyse des offres.
            </p>
          </div>
        ) : (
          drafts?.map((draft) => (
            <div key={draft.id} className="card p-4 hover:shadow-md transition-shadow">
              <div className="flex items-start justify-between gap-4">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="font-semibold text-gray-900 truncate">{draft.subject}</span>
                    <DraftStatusBadge status={draft.status} validated={draft.validated_by_human} />
                  </div>
                  <p className="text-sm text-gray-500 mt-0.5">
                    {draft.job?.company && `${draft.job.company} · `}
                    {draft.recipient || <em className="text-orange-500">Destinataire manquant</em>}
                  </p>
                  {draft.status !== 'sent' && !draft.validated_by_human && (
                    <div className="flex items-center gap-1 mt-1 text-xs text-amber-600">
                      <Clock className="w-3 h-3" />
                      En attente de votre validation
                    </div>
                  )}
                  {draft.status === 'sent' && (
                    <div className="flex items-center gap-1 mt-1 text-xs text-green-600">
                      <Send className="w-3 h-3" />
                      Envoyé le {new Date(draft.sent_at).toLocaleDateString('fr-FR')}
                    </div>
                  )}
                </div>
                <Link to={`/emails/${draft.id}`} className="btn-secondary p-2">
                  <ChevronRight className="w-4 h-4" />
                </Link>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  )
}
