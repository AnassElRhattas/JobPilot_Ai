import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { fetchJobs, archiveJob, generateAllDrafts } from '../services/api'
import { Briefcase, ExternalLink, Archive, ChevronRight, Search, Filter, Sparkles, Mail, CheckCircle2 } from 'lucide-react'
import clsx from 'clsx'

function ScoreBadge({ score }) {
  const color =
    score >= 80 ? 'bg-green-100 text-green-800' :
    score >= 60 ? 'bg-yellow-100 text-yellow-800' :
                  'bg-red-100 text-red-800'
  return (
    <span className={clsx('badge text-xs font-bold', color)}>
      {score}/100
    </span>
  )
}

function StatusBadge({ status }) {
  const map = {
    new:              'badge-blue',
    analyzed:         'badge-purple',
    email_generated:  'badge-yellow',
    sent:             'badge-green',
    archived:         'badge-gray',
    rejected:         'badge-red',
  }
  const labels = {
    new:              'Nouveau',
    analyzed:         'Analysé',
    email_generated:  'Email prêt',
    sent:             'Envoyé',
    archived:         'Archivé',
    rejected:         'Rejeté',
  }
  return <span className={map[status] || 'badge-gray'}>{labels[status] || status}</span>
}

export default function Jobs() {
  const qc = useQueryClient()
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)

  const [feedbackMsg, setFeedbackMsg] = useState('')

  const { data, isLoading } = useQuery({
    queryKey: ['jobs', page, search],
    queryFn: () => fetchJobs({ page, per_page: 20, search: search || undefined }),
    keepPreviousData: true,
  })

  const { mutate: archive } = useMutation({
    mutationFn: archiveJob,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['jobs'] }),
  })

  const { mutate: doGenerateAll, isPending: isGeneratingAll } = useMutation({
    mutationFn: () => generateAllDrafts(),
    onSuccess: (res) => {
      qc.invalidateQueries({ queryKey: ['jobs'] })
      qc.invalidateQueries({ queryKey: ['emails'] })
      setFeedbackMsg(res.message || 'Brouillons générés avec succès !')
      setTimeout(() => setFeedbackMsg(''), 5000)
    },
  })

  return (
    <div className="p-8 max-w-6xl mx-auto">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
            <Briefcase className="w-6 h-6 text-brand-600" />
            Offres
          </h1>
          <p className="text-gray-500 mt-1">
            {data?.total ?? '…'} offres détectées
          </p>
        </div>
        <button
          type="button"
          onClick={() => doGenerateAll()}
          disabled={isGeneratingAll}
          className="btn-primary flex items-center gap-2"
        >
          <Sparkles className="w-4 h-4" />
          {isGeneratingAll ? 'Rédaction IA en cours...' : 'Rédiger les candidatures IA'}
        </button>
      </div>

      {feedbackMsg && (
        <div className="p-3 mb-4 rounded-lg bg-emerald-50 text-emerald-800 border border-emerald-200 text-xs flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 flex-shrink-0" />
          {feedbackMsg}
        </div>
      )}

      {/* Filtres */}
      <div className="card p-4 mb-6 flex gap-3">
        <div className="flex-1 relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
          <input
            className="input pl-9"
            placeholder="Rechercher par titre, entreprise…"
            value={search}
            onChange={(e) => { setSearch(e.target.value); setPage(1) }}
          />
        </div>
        <button className="btn-secondary">
          <Filter className="w-4 h-4" />
          Filtres
        </button>
      </div>

      {/* Liste */}
      <div className="space-y-3">
        {isLoading ? (
          [...Array(5)].map((_, i) => (
            <div key={i} className="card p-4 animate-pulse">
              <div className="h-4 bg-gray-200 rounded w-1/3 mb-2" />
              <div className="h-3 bg-gray-200 rounded w-1/4" />
            </div>
          ))
        ) : data?.items?.length === 0 ? (
          <div className="card p-12 text-center">
            <Briefcase className="w-10 h-10 text-gray-300 mx-auto mb-3" />
            <p className="text-gray-500">Aucune offre trouvée.</p>
            <p className="text-sm text-gray-400 mt-1">
              Lancez une recherche depuis le dashboard.
            </p>
          </div>
        ) : (
          data?.items?.map((job) => (
            <div key={job.id} className="card p-4 hover:shadow-md transition-shadow">
              <div className="flex items-start justify-between gap-4">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 flex-wrap">
                    <Link
                      to={`/jobs/${job.id}`}
                      className="font-semibold text-gray-900 hover:text-brand-600 truncate"
                    >
                      {job.title}
                    </Link>
                    {job.analysis && <ScoreBadge score={job.analysis.final_score} />}
                    <StatusBadge status={job.status} />
                    {job.email_draft_id && (
                      <Link
                        to={`/emails/${job.email_draft_id}`}
                        className="text-xs bg-brand-50 hover:bg-brand-100 text-brand-700 px-2 py-0.5 rounded-full flex items-center gap-1 font-medium transition-colors"
                      >
                        <Mail className="w-3 h-3" />
                        Brouillon prêt
                      </Link>
                    )}
                  </div>
                  <p className="text-sm text-gray-500 mt-0.5">
                    {[job.company, job.location, job.duration].filter(Boolean).join(' · ')}
                  </p>
                  {job.analysis?.matched_skills?.length > 0 && (
                    <div className="flex gap-1 mt-2 flex-wrap">
                      {job.analysis.matched_skills.slice(0, 5).map((s) => (
                        <span key={s} className="badge-blue text-xs">{s}</span>
                      ))}
                    </div>
                  )}
                </div>
                <div className="flex items-center gap-2">
                  {job.source_url && (
                    <a
                      href={job.source_url}
                      target="_blank"
                      rel="noreferrer"
                      className="btn-secondary p-2"
                      title="Voir l'offre"
                    >
                      <ExternalLink className="w-4 h-4" />
                    </a>
                  )}
                  <button
                    className="btn-secondary p-2"
                    title="Archiver"
                    onClick={() => archive(job.id)}
                  >
                    <Archive className="w-4 h-4" />
                  </button>
                  <Link to={`/jobs/${job.id}`} className="btn-secondary p-2">
                    <ChevronRight className="w-4 h-4" />
                  </Link>
                </div>
              </div>
            </div>
          ))
        )}
      </div>

      {/* Pagination */}
      {data && data.pages > 1 && (
        <div className="flex justify-center gap-2 mt-6">
          <button
            className="btn-secondary"
            disabled={page === 1}
            onClick={() => setPage(p => p - 1)}
          >
            Précédent
          </button>
          <span className="px-4 py-2 text-sm text-gray-600">
            Page {page} / {data.pages}
          </span>
          <button
            className="btn-secondary"
            disabled={page === data.pages}
            onClick={() => setPage(p => p + 1)}
          >
            Suivant
          </button>
        </div>
      )}
    </div>
  )
}
