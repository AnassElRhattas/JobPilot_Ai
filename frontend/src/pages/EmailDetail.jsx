import { useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { fetchDraft, updateDraft, validateDraft, sendEmail } from '../services/api'
import {
  ArrowLeft, Mail, User, FileText, CheckCircle2, Send,
  AlertTriangle, Edit3, Save, Shield
} from 'lucide-react'
import clsx from 'clsx'

export default function EmailDetail() {
  const { id } = useParams()
  const navigate = useNavigate()
  const qc = useQueryClient()

  const [editing, setEditing] = useState(false)
  const [form, setForm] = useState(null)
  const [confirmSend, setConfirmSend] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const { data: draft, isLoading } = useQuery({
    queryKey: ['email', id],
    queryFn: () => fetchDraft(id),
    onSuccess: (d) => {
      if (!form) setForm({ recipient: d.recipient, cc: d.cc, subject: d.subject, body: d.body })
    },
  })

  const { mutate: save, isPending: isSaving } = useMutation({
    mutationFn: (data) => updateDraft(id, data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['email', id] })
      setEditing(false)
      setSuccess('Brouillon sauvegardé.')
      setTimeout(() => setSuccess(''), 3000)
    },
    onError: (e) => setError(e.message),
  })

  const { mutate: validate, isPending: isValidating } = useMutation({
    mutationFn: () => validateDraft(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['email', id] })
      setSuccess('Email validé ! Vous pouvez maintenant l\'envoyer.')
    },
    onError: (e) => setError(e.message),
  })

  const { mutate: send, isPending: isSending } = useMutation({
    mutationFn: () => sendEmail(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['email', id] })
      setSuccess('Email envoyé avec succès ! La candidature est enregistrée.')
      setConfirmSend(false)
    },
    onError: (e) => {
      setError(e.message)
      setConfirmSend(false)
    },
  })

  if (isLoading) {
    return (
      <div className="p-8 max-w-3xl mx-auto animate-pulse space-y-4">
        <div className="h-6 bg-gray-200 rounded w-1/2" />
        <div className="card p-6 h-96 bg-gray-100" />
      </div>
    )
  }

  if (!draft) return null

  const isSent = draft.status === 'sent'
  const isValidated = draft.validated_by_human
  const displayForm = form || {
    recipient: draft.recipient,
    cc: draft.cc,
    subject: draft.subject,
    body: draft.body,
  }

  return (
    <div className="p-8 max-w-3xl mx-auto">
      {/* Back */}
      <button
        className="flex items-center gap-1.5 text-sm text-gray-500 hover:text-gray-900 mb-6"
        onClick={() => navigate(-1)}
      >
        <ArrowLeft className="w-4 h-4" />
        Retour aux emails
      </button>

      {/* Header */}
      <div className="flex items-start justify-between mb-6">
        <div>
          <h1 className="text-xl font-bold text-gray-900 flex items-center gap-2">
            <Mail className="w-5 h-5 text-brand-600" />
            Brouillon de candidature
          </h1>
          {draft.job && (
            <p className="text-sm text-gray-500 mt-1">
              {draft.job.company} · {draft.job.title}
            </p>
          )}
        </div>
        <div className="flex gap-2">
          {!isSent && !editing && (
            <button className="btn-secondary" onClick={() => setEditing(true)}>
              <Edit3 className="w-4 h-4" />
              Modifier
            </button>
          )}
          {editing && (
            <>
              <button className="btn-secondary" onClick={() => setEditing(false)}>Annuler</button>
              <button
                className="btn-primary"
                disabled={isSaving}
                onClick={() => save(displayForm)}
              >
                <Save className="w-4 h-4" />
                Sauvegarder
              </button>
            </>
          )}
        </div>
      </div>

      {/* Alertes */}
      {error && (
        <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-lg flex items-start gap-2 text-sm text-red-700">
          <AlertTriangle className="w-4 h-4 flex-shrink-0 mt-0.5" />
          {error}
        </div>
      )}
      {success && (
        <div className="mb-4 p-3 bg-green-50 border border-green-200 rounded-lg flex items-start gap-2 text-sm text-green-700">
          <CheckCircle2 className="w-4 h-4 flex-shrink-0 mt-0.5" />
          {success}
        </div>
      )}

      {/* Corps de l'email */}
      <div className="card divide-y divide-gray-100">
        {/* Destinataire */}
        <div className="p-4 flex items-center gap-3">
          <User className="w-4 h-4 text-gray-400 flex-shrink-0" />
          <div className="flex-1">
            <label className="label">Destinataire</label>
            {editing ? (
              <input
                className="input"
                value={displayForm.recipient || ''}
                onChange={(e) => setForm(f => ({ ...f, recipient: e.target.value }))}
                placeholder="rh@entreprise.com"
              />
            ) : (
              <p className={clsx('text-sm', !draft.recipient && 'text-orange-500 italic')}>
                {draft.recipient || 'Destinataire manquant — à renseigner'}
              </p>
            )}
          </div>
        </div>

        {/* Objet */}
        <div className="p-4 flex items-center gap-3">
          <FileText className="w-4 h-4 text-gray-400 flex-shrink-0" />
          <div className="flex-1">
            <label className="label">Objet</label>
            {editing ? (
              <input
                className="input"
                value={displayForm.subject || ''}
                onChange={(e) => setForm(f => ({ ...f, subject: e.target.value }))}
              />
            ) : (
              <p className="text-sm font-medium text-gray-900">{draft.subject}</p>
            )}
          </div>
        </div>

        {/* Corps */}
        <div className="p-4">
          <label className="label flex items-center gap-2">
            <Mail className="w-4 h-4 text-gray-400" />
            Corps de l'email
          </label>
          {editing ? (
            <textarea
              className="input mt-2 min-h-64 font-mono text-xs"
              value={displayForm.body || ''}
              onChange={(e) => setForm(f => ({ ...f, body: e.target.value }))}
            />
          ) : (
            <div className="mt-2 p-4 bg-gray-50 rounded-lg text-sm text-gray-700 whitespace-pre-wrap leading-relaxed font-mono">
              {draft.body}
            </div>
          )}
        </div>
      </div>

      {/* Zone d'action — Validation & Envoi */}
      {!isSent && (
        <div className="mt-6 card p-6 bg-gradient-to-br from-blue-50 to-indigo-50 border-blue-200">
          <div className="flex items-start gap-3 mb-4">
            <Shield className="w-5 h-5 text-brand-600 flex-shrink-0 mt-0.5" />
            <div>
              <p className="text-sm font-semibold text-gray-900">Validation humaine requise</p>
              <p className="text-xs text-gray-600 mt-0.5">
                Lisez attentivement l'email. Étape 1 : validez. Étape 2 : envoyez.
              </p>
            </div>
          </div>

          <div className="flex flex-col sm:flex-row gap-3">
            {!isValidated && (
              <button
                className="btn-secondary flex-1"
                disabled={isValidating}
                onClick={() => { setError(''); validate() }}
              >
                <CheckCircle2 className="w-4 h-4" />
                {isValidating ? 'Validation…' : '① Valider le contenu'}
              </button>
            )}

            {isValidated && !confirmSend && (
              <button
                className="btn-success flex-1"
                onClick={() => setConfirmSend(true)}
              >
                <Send className="w-4 h-4" />
                ② Envoyer cette candidature
              </button>
            )}

            {confirmSend && (
              <div className="flex-1 p-3 bg-green-50 border border-green-300 rounded-lg">
                <p className="text-sm font-semibold text-green-800 mb-3">
                  Confirmer l'envoi à {draft.recipient} ?
                </p>
                <div className="flex gap-2">
                  <button className="btn-success" disabled={isSending} onClick={() => { setError(''); send() }}>
                    {isSending ? 'Envoi en cours…' : 'Oui, envoyer'}
                  </button>
                  <button className="btn-secondary" onClick={() => setConfirmSend(false)}>
                    Annuler
                  </button>
                </div>
              </div>
            )}
          </div>

          {isValidated && !confirmSend && (
            <p className="text-xs text-green-700 mt-2 flex items-center gap-1">
              <CheckCircle2 className="w-3 h-3" />
              Contenu validé le {new Date(draft.validated_at).toLocaleString('fr-FR')}
            </p>
          )}
        </div>
      )}

      {/* Email déjà envoyé */}
      {isSent && (
        <div className="mt-6 card p-6 bg-green-50 border-green-200">
          <div className="flex items-center gap-3">
            <Send className="w-5 h-5 text-green-600" />
            <div>
              <p className="text-sm font-semibold text-green-800">Email envoyé</p>
              <p className="text-xs text-green-700 mt-0.5">
                Envoyé le {new Date(draft.sent_at).toLocaleString('fr-FR')} · Candidature enregistrée
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
