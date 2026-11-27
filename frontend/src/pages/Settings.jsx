import { useState, useEffect } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
  fetchProfile, createProfile, updateProfile,
  fetchEmailSettings, connectEmail, disconnectEmail, sendTestEmail,
  fetchGmailAuthUrl, fetchGmailStatus, disconnectGmail, sendGmailTest
} from '../services/api'
import { Settings as SettingsIcon, User, Save, Plus, X, Mail, CheckCircle2, AlertTriangle, Send, LogOut, ExternalLink, ShieldCheck } from 'lucide-react'

const SKILLS_SUGGESTIONS = [
  'React', 'Vue.js', 'Angular', 'JavaScript', 'TypeScript',
  'Laravel', 'PHP', 'Python', 'FastAPI', 'Django',
  'Java', 'Spring Boot', 'Node.js', 'Express',
  'MySQL', 'PostgreSQL', 'MongoDB',
  'Docker', 'Git', 'REST API', 'GraphQL',
]

function TagInput({ label, value = [], onChange, suggestions = [] }) {
  const [input, setInput] = useState('')

  const add = (tag) => {
    const clean = tag.trim()
    if (clean && !value.includes(clean)) {
      onChange([...value, clean])
    }
    setInput('')
  }

  const remove = (tag) => onChange(value.filter(t => t !== tag))

  return (
    <div>
      <label className="label">{label}</label>
      <div className="flex flex-wrap gap-1.5 p-2 border border-gray-300 rounded-lg min-h-10 focus-within:ring-2 focus-within:ring-brand-500 focus-within:border-transparent">
        {value.map(tag => (
          <span key={tag} className="flex items-center gap-1 badge-blue">
            {tag}
            <button onClick={() => remove(tag)} className="hover:text-blue-600">
              <X className="w-3 h-3" />
            </button>
          </span>
        ))}
        <input
          className="flex-1 min-w-20 text-sm outline-none bg-transparent"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ',') { e.preventDefault(); add(input) } }}
          placeholder="Tapez et Entrée…"
        />
      </div>
      {suggestions.length > 0 && (
        <div className="flex flex-wrap gap-1 mt-1.5">
          {suggestions.filter(s => !value.includes(s)).slice(0, 8).map(s => (
            <button
              key={s}
              className="text-xs px-2 py-0.5 bg-gray-100 text-gray-600 rounded hover:bg-brand-100 hover:text-brand-700 transition-colors"
              onClick={() => add(s)}
            >
              + {s}
            </button>
          ))}
        </div>
      )}
    </div>
  )
}

export default function Settings() {
  const qc = useQueryClient()

  const [form, setForm] = useState({
    name: '', email: '', education: 'Master 2 Ingénierie Logicielle',
    school: '', stage_type: 'Stage PFE', duration_min: 4, duration_max: 6,
    start_date: '2027-01', countries: ['France', 'Maroc'],
    mobility: ['remote', 'hybrid', 'onsite'],
    skills: ['React', 'Laravel', 'Java', 'Spring Boot', 'MySQL', 'Docker'],
    job_titles: ['Full Stack', 'Backend', 'Software Engineer'],
    level: 'Stage, Junior compatible',
    convention_available: true, convention_country: 'Maroc',
    exclude_keywords: ['Senior', 'CDI', '5 ans d\'expérience', 'Confirmé'],
    min_score: 60, bio: '', portfolio_url: '', linkedin_url: '', github_url: '',
  })
  const [saved, setSaved] = useState(false)
  const [profileId, setProfileId] = useState(null)
  const [emailForm, setEmailForm] = useState({
    provider: 'smtp',
    smtp_host: 'smtp.gmail.com',
    smtp_port: 587,
    smtp_user: '',
    smtp_password: '',
    smtp_use_tls: true,
    sender_name: 'Anass El Rhattas',
    sender_email: '',
  })
  const [emailMsg, setEmailMsg] = useState({ text: '', type: '' })

  const { data: emailSettings, refetch: refetchEmailSettings } = useQuery({
    queryKey: ['emailSettings'],
    queryFn: fetchEmailSettings,
    onSuccess: (cfg) => {
      if (cfg) {
        setEmailForm(f => ({
          ...f,
          smtp_host: cfg.smtp_host || 'smtp.gmail.com',
          smtp_port: cfg.smtp_port || 587,
          smtp_user: cfg.smtp_user || '',
          sender_name: cfg.sender_name || 'Anass El Rhattas',
          sender_email: cfg.sender_email || cfg.smtp_user || '',
          smtp_use_tls: cfg.smtp_use_tls ?? true,
        }))
      }
    }
  })

  const { mutate: doConnectEmail, isPending: isConnectingEmail } = useMutation({
    mutationFn: connectEmail,
    onSuccess: (res) => {
      setEmailMsg({ text: res.message || 'Email connecté avec succès !', type: 'success' })
      refetchEmailSettings()
      setTimeout(() => setEmailMsg({ text: '', type: '' }), 4000)
    },
    onError: (err) => {
      setEmailMsg({ text: err.message, type: 'error' })
    }
  })

  const { mutate: doDisconnectEmail } = useMutation({
    mutationFn: disconnectEmail,
    onSuccess: () => {
      setEmailMsg({ text: 'Compte email déconnecté.', type: 'info' })
      refetchEmailSettings()
      setTimeout(() => setEmailMsg({ text: '', type: '' }), 3000)
    }
  })

  const { mutate: doSendTest, isPending: isSendingTest } = useMutation({
    mutationFn: () => sendTestEmail({}),
    onSuccess: (res) => {
      setEmailMsg({ text: res.message || 'Email de test envoyé avec succès !', type: 'success' })
      setTimeout(() => setEmailMsg({ text: '', type: '' }), 4000)
    },
    onError: (err) => {
      setEmailMsg({ text: err.message, type: 'error' })
    }
  })

  // ─── Gmail OAuth 2.0 ─────────────────────────────────
  const { data: gmailStatus, refetch: refetchGmailStatus } = useQuery({
    queryKey: ['gmailStatus'],
    queryFn: fetchGmailStatus,
  })

  useEffect(() => {
    const handleMsg = (e) => {
      if (e.data?.type === 'GMAIL_OAUTH_SUCCESS') {
        refetchGmailStatus()
        setEmailMsg({ text: `Compte Gmail (${e.data.email}) connecté avec succès !`, type: 'success' })
        setTimeout(() => setEmailMsg({ text: '', type: '' }), 4000)
      }
    }
    window.addEventListener('message', handleMsg)
    return () => window.removeEventListener('message', handleMsg)
  }, [refetchGmailStatus])

  const [isOpeningGmail, setIsOpeningGmail] = useState(false)
  const handleConnectGmail = async () => {
    setIsOpeningGmail(true)
    try {
      const res = await fetchGmailAuthUrl()
      if (res.url) {
        window.open(res.url, 'gmail_oauth', 'width=600,height=700')
      } else if (res.error) {
        setEmailMsg({ text: res.error, type: 'error' })
      }
    } catch (err) {
      setEmailMsg({ text: err.message || "Erreur lors de l'ouverture de Google OAuth", type: 'error' })
    } finally {
      setIsOpeningGmail(false)
    }
  }

  const { mutate: doDisconnectGmail } = useMutation({
    mutationFn: disconnectGmail,
    onSuccess: () => {
      setEmailMsg({ text: 'Compte Gmail déconnecté.', type: 'info' })
      refetchGmailStatus()
      setTimeout(() => setEmailMsg({ text: '', type: '' }), 3000)
    }
  })

  const { mutate: doSendGmailTest, isPending: isSendingGmailTest } = useMutation({
    mutationFn: () => sendGmailTest({}),
    onSuccess: (res) => {
      setEmailMsg({ text: res.message || 'Email de test envoyé avec succès via Gmail !', type: 'success' })
      setTimeout(() => setEmailMsg({ text: '', type: '' }), 4000)
    },
    onError: (err) => {
      setEmailMsg({ text: err.message, type: 'error' })
    }
  })

  const { data: profile } = useQuery({
    queryKey: ['profile'],
    queryFn: fetchProfile,
    retry: false,
    onSuccess: (p) => {
      setProfileId(p.id)
      setForm({
        name: p.name || '', email: p.email || '', education: p.education || '',
        school: p.school || '', stage_type: p.stage_type || 'Stage PFE',
        duration_min: p.duration_min || 4, duration_max: p.duration_max || 6,
        start_date: p.start_date || '', countries: p.countries || [],
        mobility: p.mobility || [], skills: p.skills || [],
        job_titles: p.job_titles || [], level: p.level || '',
        convention_available: p.convention_available ?? true,
        convention_country: p.convention_country || 'Maroc',
        exclude_keywords: p.exclude_keywords || [],
        min_score: p.min_score || 60, bio: p.bio || '',
        portfolio_url: p.portfolio_url || '', linkedin_url: p.linkedin_url || '',
        github_url: p.github_url || '',
      })
    },
  })

  const { mutate: save, isPending } = useMutation({
    mutationFn: (data) => profileId ? updateProfile(profileId, data) : createProfile(data),
    onSuccess: (p) => {
      setProfileId(p.id)
      qc.invalidateQueries({ queryKey: ['profile'] })
      setSaved(true)
      setTimeout(() => setSaved(false), 3000)
    },
  })

  const field = (key) => ({
    value: form[key] || '',
    onChange: (e) => setForm(f => ({ ...f, [key]: e.target.value })),
  })

  const mobility_options = [
    { value: 'remote',  label: 'Télétravail' },
    { value: 'hybrid',  label: 'Hybride' },
    { value: 'onsite',  label: 'Sur site' },
  ]

  return (
    <div className="p-8 max-w-3xl mx-auto">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
            <SettingsIcon className="w-6 h-6 text-brand-600" />
            Paramètres du profil
          </h1>
          <p className="text-gray-500 mt-1">Configurez vos critères de recherche de stage.</p>
        </div>
        <button
          className="btn-primary"
          disabled={isPending}
          onClick={() => save(form)}
        >
          <Save className="w-4 h-4" />
          {isPending ? 'Sauvegarde…' : saved ? 'Sauvegardé ✓' : 'Sauvegarder'}
        </button>
      </div>

      <div className="space-y-6">
        {/* Identité */}
        <div className="card p-6">
          <h2 className="text-base font-semibold text-gray-900 mb-4 flex items-center gap-2">
            <User className="w-4 h-4 text-brand-600" />
            Identité
          </h2>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="label">Nom complet</label>
              <input className="input" placeholder="Anass El Rhattas" {...field('name')} />
            </div>
            <div>
              <label className="label">Email personnel</label>
              <input className="input" type="email" placeholder="votre@email.com" {...field('email')} />
            </div>
            <div>
              <label className="label">Formation</label>
              <input className="input" {...field('education')} />
            </div>
            <div>
              <label className="label">École / Université</label>
              <input className="input" placeholder="Nom de votre établissement" {...field('school')} />
            </div>
          </div>
        </div>

        {/* Critères du stage */}
        <div className="card p-6">
          <h2 className="text-base font-semibold text-gray-900 mb-4">Critères du stage</h2>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="label">Type de stage</label>
              <select className="input" value={form.stage_type} onChange={e => setForm(f => ({ ...f, stage_type: e.target.value }))}>
                <option>Stage PFE</option>
                <option>Stage de fin d'études</option>
                <option>Stage conventionné</option>
                <option>Alternance</option>
              </select>
            </div>
            <div>
              <label className="label">Date de début</label>
              <input className="input" type="month" {...field('start_date')} />
            </div>
            <div>
              <label className="label">Durée min (mois)</label>
              <input className="input" type="number" min={1} max={12}
                value={form.duration_min}
                onChange={e => setForm(f => ({ ...f, duration_min: +e.target.value }))} />
            </div>
            <div>
              <label className="label">Durée max (mois)</label>
              <input className="input" type="number" min={1} max={12}
                value={form.duration_max}
                onChange={e => setForm(f => ({ ...f, duration_max: +e.target.value }))} />
            </div>
          </div>

          {/* Mobilité */}
          <div className="mt-4">
            <label className="label">Mode de travail accepté</label>
            <div className="flex gap-3">
              {mobility_options.map(o => (
                <label key={o.value} className="flex items-center gap-1.5 text-sm cursor-pointer">
                  <input
                    type="checkbox"
                    className="rounded"
                    checked={form.mobility.includes(o.value)}
                    onChange={e => {
                      const mob = e.target.checked
                        ? [...form.mobility, o.value]
                        : form.mobility.filter(m => m !== o.value)
                      setForm(f => ({ ...f, mobility: mob }))
                    }}
                  />
                  {o.label}
                </label>
              ))}
            </div>
          </div>

          {/* Convention */}
          <div className="mt-4 flex items-center gap-3">
            <label className="flex items-center gap-2 text-sm cursor-pointer">
              <input
                type="checkbox"
                className="rounded"
                checked={form.convention_available}
                onChange={e => setForm(f => ({ ...f, convention_available: e.target.checked }))}
              />
              Convention universitaire disponible
            </label>
            <input
              className="input w-40"
              placeholder="Pays (ex: Maroc)"
              value={form.convention_country || ''}
              onChange={e => setForm(f => ({ ...f, convention_country: e.target.value }))}
            />
          </div>
        </div>

        {/* Compétences */}
        <div className="card p-6">
          <h2 className="text-base font-semibold text-gray-900 mb-4">Compétences & Préférences</h2>
          <div className="space-y-4">
            <TagInput
              label="Technologies maîtrisées"
              value={form.skills}
              onChange={v => setForm(f => ({ ...f, skills: v }))}
              suggestions={SKILLS_SUGGESTIONS}
            />
            <TagInput
              label="Intitulés de postes recherchés"
              value={form.job_titles}
              onChange={v => setForm(f => ({ ...f, job_titles: v }))}
              suggestions={['Full Stack', 'Backend', 'Frontend', 'Software Engineer', 'Data', 'DevOps']}
            />
            <TagInput
              label="Pays / Localisations"
              value={form.countries}
              onChange={v => setForm(f => ({ ...f, countries: v }))}
              suggestions={['France', 'Maroc', 'Belgique', 'Suisse', 'Canada']}
            />
            <TagInput
              label="Mots-clés à exclure"
              value={form.exclude_keywords}
              onChange={v => setForm(f => ({ ...f, exclude_keywords: v }))}
              suggestions={['Senior', 'CDI', '5 ans d\'expérience', 'Confirmé', 'Expert', 'Lead']}
            />
          </div>

          <div className="mt-4">
            <label className="label">Score minimum pour afficher une offre</label>
            <div className="flex items-center gap-3">
              <input
                type="range" min={0} max={100} step={5}
                value={form.min_score}
                onChange={e => setForm(f => ({ ...f, min_score: +e.target.value }))}
                className="flex-1"
              />
              <span className="text-sm font-bold text-brand-700 w-10 text-right">{form.min_score}</span>
            </div>
          </div>
        </div>

        {/* Connexion Email */}
        <div className="card p-6 border-brand-200 bg-gradient-to-br from-white to-blue-50/30">
          <div className="flex items-start justify-between mb-4">
            <div>
              <h2 className="text-base font-semibold text-gray-900 flex items-center gap-2">
                <Mail className="w-5 h-5 text-brand-600" />
                Connexion Email (Envoi des candidatures)
              </h2>
              <p className="text-xs text-gray-500 mt-1">
                Choisissez votre méthode d'envoi. Chaque email de candidature nécessite <strong>obligatoirement votre validation</strong> avant tout envoi.
              </p>
            </div>
            {gmailStatus?.connected ? (
              <span className="badge-green flex items-center gap-1">
                <CheckCircle2 className="w-3.5 h-3.5" /> Gmail OAuth ({gmailStatus.email})
              </span>
            ) : emailSettings?.connected ? (
              <span className="badge-green flex items-center gap-1">
                <CheckCircle2 className="w-3.5 h-3.5" /> SMTP ({emailSettings.smtp_user})
              </span>
            ) : (
              <span className="badge-yellow">Non connecté</span>
            )}
          </div>

          {emailMsg.text && (
            <div className={`p-3 rounded-lg text-xs mb-4 flex items-center gap-2 ${
              emailMsg.type === 'success' ? 'bg-green-50 text-green-800 border border-green-200' :
              emailMsg.type === 'error' ? 'bg-red-50 text-red-800 border border-red-200' :
              'bg-blue-50 text-blue-800 border border-blue-200'
            }`}>
              {emailMsg.type === 'success' ? <CheckCircle2 className="w-4 h-4 flex-shrink-0" /> : <AlertTriangle className="w-4 h-4 flex-shrink-0" />}
              {emailMsg.text}
            </div>
          )}

          {/* Option 1 : Google Gmail OAuth 2.0 (Recommandé) */}
          <div className="p-4 rounded-xl border border-blue-200 bg-white mb-5 shadow-xs">
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center gap-2.5">
                <svg className="w-5 h-5 flex-shrink-0" viewBox="0 0 24 24">
                  <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" />
                  <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" />
                  <path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.06H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.94l2.85-2.22.81-.63z" />
                  <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.06l3.66 2.84c.87-2.6 3.3-4.52 6.16-4.52z" />
                </svg>
                <div>
                  <h3 className="text-sm font-semibold text-gray-900 flex items-center gap-2">
                    Connexion directe avec Google Gmail
                    <span className="text-[10px] uppercase font-bold tracking-wider px-2 py-0.5 bg-blue-100 text-blue-700 rounded-full">Recommandé</span>
                  </h3>
                  <p className="text-xs text-gray-500">Connexion sécurisée OAuth 2.0 officielle — aucun mot de passe d'application requis.</p>
                </div>
              </div>

              {gmailStatus?.connected && (
                <span className="badge-green text-xs flex items-center gap-1">
                  <CheckCircle2 className="w-3.5 h-3.5" /> Actif
                </span>
              )}
            </div>

            {gmailStatus?.connected ? (
              <div className="bg-emerald-50/70 border border-emerald-200 rounded-lg p-3.5 mt-2">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                  <div>
                    <p className="text-xs font-medium text-emerald-900">
                      Connecté avec succès : <strong>{gmailStatus.email}</strong>
                    </p>
                    <p className="text-[11px] text-emerald-700 mt-0.5">
                      Les candidatures validées seront envoyées depuis cette adresse via l'API Gmail.
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      className="text-xs px-3 py-1.5 bg-white border border-emerald-300 text-emerald-800 rounded-lg hover:bg-emerald-100 flex items-center gap-1.5 transition-colors"
                      disabled={isSendingGmailTest}
                      onClick={() => doSendGmailTest()}
                    >
                      <Send className="w-3.5 h-3.5" />
                      {isSendingGmailTest ? 'Envoi...' : 'Tester l\'envoi'}
                    </button>
                    <button
                      type="button"
                      className="text-xs px-3 py-1.5 bg-white border border-red-200 text-red-600 rounded-lg hover:bg-red-50 flex items-center gap-1.5 transition-colors"
                      onClick={() => doDisconnectGmail()}
                    >
                      <LogOut className="w-3.5 h-3.5" />
                      Déconnecter
                    </button>
                  </div>
                </div>
              </div>
            ) : (
              <div className="mt-3">
                <button
                  type="button"
                  className="px-4 py-2.5 bg-white border border-gray-300 hover:border-gray-400 hover:bg-gray-50 text-gray-800 font-medium text-xs rounded-lg shadow-xs hover:shadow transition-all flex items-center gap-2.5"
                  disabled={isOpeningGmail}
                  onClick={handleConnectGmail}
                >
                  <svg className="w-4 h-4" viewBox="0 0 24 24">
                    <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" />
                    <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" />
                    <path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.06H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.94l2.85-2.22.81-.63z" />
                    <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.06l3.66 2.84c.87-2.6 3.3-4.52 6.16-4.52z" />
                  </svg>
                  {isOpeningGmail ? 'Ouverture...' : 'Se connecter avec Google / Gmail'}
                  <ExternalLink className="w-3.5 h-3.5 text-gray-400" />
                </button>
                <p className="text-[11px] text-gray-400 mt-2">
                  Une fenêtre Google sécurisée s'ouvrira pour autoriser JobPilot AI à envoyer vos candidatures validées.
                </p>
              </div>
            )}
          </div>

          {/* Option 2 : Configuration alternative SMTP */}
          <details className="text-xs bg-white rounded-xl border border-gray-200 p-4">
            <summary className="font-semibold text-gray-700 cursor-pointer hover:text-gray-900 select-none flex items-center justify-between">
              <span>⚙️ Alternative : Configuration manuelle SMTP (Mot de passe d'application, Outlook...)</span>
              <span className="text-gray-400 text-[11px] font-normal">Dérouler</span>
            </summary>
            <div className="pt-4 border-t border-gray-100 mt-3">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="label">Votre adresse email</label>
                  <input
                    className="input"
                    type="email"
                    placeholder="votre.email@gmail.com"
                    value={emailForm.smtp_user}
                    onChange={e => setEmailForm(f => ({ ...f, smtp_user: e.target.value, sender_email: e.target.value }))}
                  />
                </div>
                <div>
                  <label className="label">
                    Mot de passe {emailForm.smtp_host.includes('gmail') && '(Mot de passe d\'application)'}
                  </label>
                  <input
                    className="input"
                    type="password"
                    placeholder={emailSettings?.has_password ? "••••••••••••••••" : "Mot de passe d'application"}
                    value={emailForm.smtp_password}
                    onChange={e => setEmailForm(f => ({ ...f, smtp_password: e.target.value }))}
                  />
                  <p className="text-[11px] text-gray-400 mt-1">
                    Pour Gmail sans OAuth : mot de passe d'application 16 caractères requis.
                  </p>
                </div>
                <div>
                  <label className="label">Serveur SMTP</label>
                  <input
                    className="input"
                    placeholder="smtp.gmail.com"
                    value={emailForm.smtp_host}
                    onChange={e => setEmailForm(f => ({ ...f, smtp_host: e.target.value }))}
                  />
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <div>
                    <label className="label">Port</label>
                    <input
                      className="input"
                      type="number"
                      value={emailForm.smtp_port}
                      onChange={e => setEmailForm(f => ({ ...f, smtp_port: +e.target.value }))}
                    />
                  </div>
                  <div>
                    <label className="label">Nom affiché</label>
                    <input
                      className="input"
                      value={emailForm.sender_name}
                      onChange={e => setEmailForm(f => ({ ...f, sender_name: e.target.value }))}
                    />
                  </div>
                </div>
              </div>

              <div className="flex flex-wrap gap-2 mt-4 pt-3 border-t border-gray-100">
                <button
                  type="button"
                  className="btn-primary"
                  disabled={isConnectingEmail || !emailForm.smtp_user || !emailForm.smtp_password}
                  onClick={() => doConnectEmail(emailForm)}
                >
                  <Mail className="w-4 h-4" />
                  {isConnectingEmail ? 'Test de connexion...' : 'Tester et Connecter SMTP'}
                </button>

                {emailSettings?.connected && (
                  <>
                    <button
                      type="button"
                      className="btn-secondary"
                      disabled={isSendingTest}
                      onClick={() => doSendTest()}
                    >
                      <Send className="w-4 h-4" />
                      {isSendingTest ? 'Envoi...' : 'Envoyer un email de test SMTP'}
                    </button>
                    <button
                      type="button"
                      className="btn-secondary text-red-600 hover:bg-red-50"
                      onClick={() => doDisconnectEmail()}
                    >
                      <LogOut className="w-4 h-4" />
                      Déconnecter SMTP
                    </button>
                  </>
                )}
              </div>
            </div>
          </details>
        </div>

        {/* Bio & Liens */}
        <div className="card p-6">
          <h2 className="text-base font-semibold text-gray-900 mb-4">Bio & Liens (pour les emails)</h2>
          <div className="space-y-4">
            <div>
              <label className="label">Bio courte (utilisée dans les emails générés)</label>
              <textarea
                className="input min-h-24"
                placeholder="Décrivez-vous en quelques phrases…"
                {...field('bio')}
              />
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="label">Portfolio</label>
                <input className="input" type="url" placeholder="https://…" {...field('portfolio_url')} />
              </div>
              <div>
                <label className="label">LinkedIn</label>
                <input className="input" type="url" placeholder="https://linkedin.com/in/…" {...field('linkedin_url')} />
              </div>
              <div>
                <label className="label">GitHub</label>
                <input className="input" type="url" placeholder="https://github.com/…" {...field('github_url')} />
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
