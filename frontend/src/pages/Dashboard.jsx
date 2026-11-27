import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { fetchStats, triggerSearch } from '../services/api'
import {
  Briefcase, Mail, Send, Star, RefreshCw, Clock, Zap, TrendingUp
} from 'lucide-react'
import { formatDistanceToNow } from 'date-fns'
import { fr } from 'date-fns/locale'
import clsx from 'clsx'

function StatCard({ icon: Icon, label, value, color = 'blue', subtitle }) {
  const colors = {
    blue:   'bg-blue-50 text-blue-600',
    green:  'bg-green-50 text-green-600',
    yellow: 'bg-yellow-50 text-yellow-600',
    purple: 'bg-purple-50 text-purple-600',
  }
  return (
    <div className="card p-6">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-sm text-gray-500 font-medium">{label}</p>
          <p className="text-3xl font-bold text-gray-900 mt-1">{value ?? '—'}</p>
          {subtitle && <p className="text-xs text-gray-400 mt-1">{subtitle}</p>}
        </div>
        <div className={clsx('p-3 rounded-xl', colors[color])}>
          <Icon className="w-5 h-5" />
        </div>
      </div>
    </div>
  )
}

export default function Dashboard() {
  const qc = useQueryClient()

  const { data: stats, isLoading, isError } = useQuery({
    queryKey: ['stats'],
    queryFn: fetchStats,
    refetchInterval: 30_000,
  })

  const { mutate: startSearch, isPending } = useMutation({
    mutationFn: triggerSearch,
    onSuccess: () => {
      setTimeout(() => qc.invalidateQueries({ queryKey: ['stats'] }), 2000)
    },
  })

  return (
    <div className="p-8 max-w-6xl mx-auto">
      {/* Header */}
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
            <Zap className="w-6 h-6 text-brand-600" />
            JobPilot AI
          </h1>
          <p className="text-gray-500 mt-1">Agent de recherche de stages – Dashboard</p>
        </div>
        <button
          className="btn-primary"
          onClick={() => startSearch()}
          disabled={isPending}
        >
          <RefreshCw className={clsx('w-4 h-4', isPending && 'animate-spin')} />
          {isPending ? 'Recherche en cours…' : 'Lancer une recherche'}
        </button>
      </div>

      {/* Stat cards */}
      {isLoading ? (
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
          {[...Array(4)].map((_, i) => (
            <div key={i} className="card p-6 animate-pulse">
              <div className="h-4 bg-gray-200 rounded w-24 mb-3" />
              <div className="h-8 bg-gray-200 rounded w-12" />
            </div>
          ))}
        </div>
      ) : isError ? (
        <div className="card p-6 mb-8 bg-red-50 border-red-200">
          <p className="text-red-600 text-sm">
            Impossible de joindre l'API backend. Vérifiez que FastAPI est démarré sur le port 8000.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
          <StatCard
            icon={Briefcase}
            label="Offres détectées"
            value={stats?.total_jobs ?? 0}
            color="blue"
          />
          <StatCard
            icon={Star}
            label="Offres pertinentes"
            value={stats?.relevant_jobs ?? 0}
            color="purple"
            subtitle="Score ≥ 60"
          />
          <StatCard
            icon={Mail}
            label="Emails à valider"
            value={stats?.jobs_to_validate ?? 0}
            color="yellow"
          />
          <StatCard
            icon={Send}
            label="Candidatures envoyées"
            value={stats?.applications_sent ?? 0}
            color="green"
          />
        </div>
      )}

      {/* Status & dernière recherche */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Agent status */}
        <div className="card p-6">
          <h2 className="text-base font-semibold text-gray-900 mb-4 flex items-center gap-2">
            <TrendingUp className="w-4 h-4 text-brand-600" />
            Statut de l'agent
          </h2>
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-sm text-gray-600">État</span>
              <span className="flex items-center gap-1.5 text-sm font-medium text-green-700">
                <span className="w-2 h-2 bg-green-500 rounded-full" />
                Actif
              </span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-sm text-gray-600">Dernière recherche</span>
              <span className="text-sm text-gray-900">
                {stats?.last_search_at
                  ? formatDistanceToNow(new Date(stats.last_search_at), { addSuffix: true, locale: fr })
                  : 'Jamais'}
              </span>
            </div>
          </div>
        </div>

        {/* Guide rapide */}
        <div className="card p-6">
          <h2 className="text-base font-semibold text-gray-900 mb-4 flex items-center gap-2">
            <Clock className="w-4 h-4 text-brand-600" />
            Prochaines étapes
          </h2>
          <ol className="space-y-2">
            {[
              'Configurez votre profil dans Paramètres',
              'Activez les sources dans Sources',
              'Lancez une première recherche',
              'Validez les emails avant envoi',
            ].map((step, i) => (
              <li key={i} className="flex items-start gap-2 text-sm text-gray-600">
                <span className="flex-shrink-0 w-5 h-5 bg-brand-100 text-brand-700 rounded-full flex items-center justify-center text-xs font-bold mt-0.5">
                  {i + 1}
                </span>
                {step}
              </li>
            ))}
          </ol>
        </div>
      </div>
    </div>
  )
}
