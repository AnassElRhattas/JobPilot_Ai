import { useParams, Link, useNavigate } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { fetchJob, generateJobEmail } from '../services/api'
import { ArrowLeft, ExternalLink, MapPin, Clock, Building2, FileText, Mail, Sparkles, CheckCircle2 } from 'lucide-react'

export default function JobDetail() {
  const { id } = useParams()
  const navigate = useNavigate()
  const qc = useQueryClient()

  const { data: job, isLoading } = useQuery({
    queryKey: ['job', id],
    queryFn: () => fetchJob(id),
  })

  const { mutate: doGenerateEmail, isPending: isGenerating } = useMutation({
    mutationFn: () => generateJobEmail(id),
    onSuccess: (draft) => {
      qc.invalidateQueries({ queryKey: ['job', id] })
      qc.invalidateQueries({ queryKey: ['jobs'] })
      qc.invalidateQueries({ queryKey: ['emails'] })
      navigate(`/emails/${draft.id}`)
    },
  })

  if (isLoading) {
    return (
      <div className="p-8 max-w-4xl mx-auto animate-pulse space-y-4">
        <div className="h-6 bg-gray-200 rounded w-1/2" />
        <div className="h-4 bg-gray-200 rounded w-1/3" />
        <div className="card p-6 h-64 bg-gray-100" />
      </div>
    )
  }

  if (!job) return null

  const score = job.analysis?.final_score
  const scoreColor = score >= 80 ? 'text-green-600' : score >= 60 ? 'text-yellow-600' : 'text-red-600'
  const barColor   = score >= 80 ? 'bg-green-500' : score >= 60 ? 'bg-yellow-500' : 'bg-red-500'

  return (
    <div className="p-8 max-w-4xl mx-auto">
      {/* Back */}
      <button
        className="flex items-center gap-1.5 text-sm text-gray-500 hover:text-gray-900 mb-6"
        onClick={() => navigate(-1)}
      >
        <ArrowLeft className="w-4 h-4" />
        Retour aux offres
      </button>

      {/* Header */}
      <div className="card p-6 mb-6">
        <div className="flex items-start justify-between gap-4">
          <div>
            <h1 className="text-xl font-bold text-gray-900">{job.title}</h1>
            <div className="flex flex-wrap gap-4 mt-2 text-sm text-gray-500">
              {job.company  && <span className="flex items-center gap-1"><Building2 className="w-4 h-4" />{job.company}</span>}
              {job.location && <span className="flex items-center gap-1"><MapPin className="w-4 h-4" />{job.location}</span>}
              {job.duration && <span className="flex items-center gap-1"><Clock className="w-4 h-4" />{job.duration}</span>}
            </div>
          </div>
          {job.source_url && (
            <a href={job.source_url} target="_blank" rel="noreferrer" className="btn-secondary flex-shrink-0">
              <ExternalLink className="w-4 h-4" />
              Voir l'offre
            </a>
          )}
        </div>

        {/* Score bar */}
        {score !== undefined && (
          <div className="mt-4">
            <div className="flex items-center justify-between mb-1">
              <span className="text-sm font-medium text-gray-700">Score de compatibilité</span>
              <span className={`text-lg font-bold ${scoreColor}`}>{score}/100</span>
            </div>
            <div className="w-full h-2 bg-gray-200 rounded-full overflow-hidden">
              <div
                className={`h-full rounded-full score-bar ${barColor}`}
                style={{ width: `${score}%` }}
              />
            </div>
          </div>
        )}
      </div>

      {/* Action Candidature & Brouillon Email */}
      <div className="card p-5 mb-6 border-brand-200 bg-gradient-to-r from-blue-50/70 to-white shadow-xs">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h2 className="text-base font-semibold text-gray-900 flex items-center gap-2">
              <Mail className="w-5 h-5 text-brand-600" />
              Candidature & Email personnalisé
            </h2>
            <p className="text-xs text-gray-500 mt-1">
              {job.email_draft_id
                ? 'Un brouillon d\'email a été préparé pour cette offre. Vous pouvez le relire et le valider avant envoi.'
                : 'Générez un email de motivation sur-mesure combinant vos compétences avec les exigences de cette offre.'}
            </p>
          </div>

          <div className="flex items-center gap-2 flex-shrink-0">
            {job.email_draft_id ? (
              <>
                <Link to={`/emails/${job.email_draft_id}`} className="btn-primary flex items-center gap-1.5">
                  <Mail className="w-4 h-4" />
                  Voir le brouillon
                </Link>
                <button
                  type="button"
                  onClick={() => doGenerateEmail()}
                  disabled={isGenerating}
                  className="btn-secondary text-xs flex items-center gap-1"
                  title="Régénérer le texte avec l'IA"
                >
                  <Sparkles className="w-3.5 h-3.5" />
                  {isGenerating ? 'Régénération...' : 'Régénérer'}
                </button>
              </>
            ) : (
              <button
                type="button"
                onClick={() => doGenerateEmail()}
                disabled={isGenerating}
                className="btn-primary flex items-center gap-1.5"
              >
                <Sparkles className="w-4 h-4" />
                {isGenerating ? 'Rédaction en cours...' : 'Rédiger l\'email avec l\'IA'}
              </button>
            )}
          </div>
        </div>
      </div>

      {/* Analyse IA */}
      {job.analysis && (
        <div className="card p-6 mb-6">
          <h2 className="text-base font-semibold text-gray-900 mb-4">Analyse IA</h2>
          {job.analysis.summary && (
            <p className="text-sm text-gray-700 mb-4 p-3 bg-gray-50 rounded-lg">{job.analysis.summary}</p>
          )}
          <div className="grid grid-cols-2 gap-4">
            <div>
              <p className="text-xs font-semibold text-green-700 mb-2">Compétences correspondantes</p>
              <div className="flex flex-wrap gap-1">
                {job.analysis.matched_skills?.map(s => (
                  <span key={s} className="badge-green text-xs">{s}</span>
                ))}
              </div>
            </div>
            <div>
              <p className="text-xs font-semibold text-orange-700 mb-2">Compétences manquantes</p>
              <div className="flex flex-wrap gap-1">
                {job.analysis.missing_skills?.map(s => (
                  <span key={s} className="badge-yellow text-xs">{s}</span>
                ))}
              </div>
            </div>
          </div>
          <div className="mt-3 pt-3 border-t border-gray-100 text-xs text-gray-400">
            Analysé par {job.analysis.ai_engine} · {job.analysis.ai_model}
          </div>
        </div>
      )}

      {/* Description */}
      {job.description && (
        <div className="card p-6">
          <h2 className="text-base font-semibold text-gray-900 mb-4 flex items-center gap-2">
            <FileText className="w-4 h-4 text-brand-600" />
            Description du poste
          </h2>
          <div className="text-sm text-gray-700 whitespace-pre-line leading-relaxed">
            {job.description}
          </div>
        </div>
      )}
    </div>
  )
}
