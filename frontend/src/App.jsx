import React, { useEffect, useState } from 'react';
import {
  Activity, AlertTriangle, BookOpen, Cpu, LogOut, Server, Shield, Sliders,
} from 'lucide-react';
import {
  Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from 'recharts';
import { apiRequest, getToken, setToken } from './api.js';

const TABS = [
  { id: 'overview', label: 'Overview', icon: Shield },
  { id: 'assets', label: 'Assets', icon: Server },
  { id: 'vulns', label: 'Vulnerabilities', icon: AlertTriangle },
  { id: 'anomalies', label: 'Anomalies & Sparsity', icon: Activity },
  { id: 'rag', label: 'Knowledge Assistant', icon: BookOpen },
  { id: 'optimizer', label: 'Risk Optimizer (GA)', icon: Sliders },
];

function SevBadge({ severity }) {
  const s = (severity || '').toLowerCase();
  const cls = s === 'critical' ? 'badge-critical' : s === 'high' ? 'badge-high' : s === 'medium' ? 'badge-medium' : 'badge-low';
  return <span className={`badge ${cls}`}>{severity}</span>;
}

function LoginView({ onLogin }) {
  const [username, setUsername] = useState('analyst');
  const [password, setPassword] = useState('AnalystDemo123!');
  const [err, setErr] = useState('');
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    setErr('');
    setLoading(true);
    try {
      const data = await apiRequest('/auth/login/', {
        method: 'POST',
        body: JSON.stringify({ username, password }),
      });
      setToken(data.token);
      onLogin(data.user);
    } catch (error) {
      setErr(error.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="login-shell">
      <form className="login-card" onSubmit={handleSubmit}>
        <div className="brand">
          <div className="brand-dot"><Cpu size={16} /></div>
          <span>CyberLens AI</span>
        </div>
        <p className="subtitle">Defensive cybersecurity monitoring, investigation, and risk-prioritization platform.</p>
        <div style={{ marginBottom: 12 }}>
          <label>Username</label>
          <input value={username} onChange={(e) => setUsername(e.target.value)} required />
        </div>
        <div style={{ marginBottom: 16 }}>
          <label>Password</label>
          <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required />
        </div>
        {err && <div className="error-text">{err}</div>}
        <button className="btn" style={{ width: '100%' }} disabled={loading}>
          {loading ? 'Signing in...' : 'Sign In'}
        </button>
        <div className="muted" style={{ fontSize: '0.78rem', marginTop: 14 }}>
          Local educational demo accounts (after running <code>seed_cyberlens</code>):<br />
          <code>admin / AdminDemo123!</code> · <code>analyst / AnalystDemo123!</code> · <code>viewer / ViewerDemo123!</code>
        </div>
      </form>
    </div>
  );
}

export default function App() {
  const [user, setUser] = useState(null);
  const [checkingAuth, setCheckingAuth] = useState(true);
  const [tab, setTab] = useState('overview');

  const [assets, setAssets] = useState([]);
  const [vulns, setVulns] = useState([]);
  const [experiments, setExperiments] = useState([]);
  const [selectedExpId, setSelectedExpId] = useState('');
  const [anomalyRecords, setAnomalyRecords] = useState([]);
  const [docs, setDocs] = useState([]);
  const [plans, setPlans] = useState([]);

  // Forms / state
  const [assetForm, setAssetForm] = useState({ name: '', asset_type: 'server', environment: 'production', criticality: 3 });
  const [csvText, setCsvText] = useState('');
  const [importMsg, setImportMsg] = useState('');
  const [question, setQuestion] = useState('When is MFA required and how should anomalies be reviewed?');
  const [ragResult, setRagResult] = useState(null);
  const [optConfig, setOptConfig] = useState({
    name: '20h Security Sprint',
    budget_hours: 20,
    random_seed: 42,
    w_severity: 0.4,
    w_criticality: 0.3,
    w_impact: 0.3,
  });
  const [activeMsg, setActiveMsg] = useState('');

  async function loadAll() {
    const [a, v, ex, d, p] = await Promise.all([
      apiRequest('/assets/'),
      apiRequest('/vulnerabilities/'),
      apiRequest('/anomalies/experiments/'),
      apiRequest('/knowledge/documents/'),
      apiRequest('/optimization/plans/'),
    ]);
    setAssets(a);
    setVulns(v);
    setExperiments(ex);
    setDocs(d);
    setPlans(p);
    const cyberExp = ex.find((x) => x.name === 'dense_b8') || ex.find((x) => x.experiment_type !== 'autoencoder_digits');
    if (cyberExp && !selectedExpId) {
      setSelectedExpId(cyberExp.id);
    }
  }

  useEffect(() => {
    if (!getToken()) {
      setCheckingAuth(false);
      return;
    }
    apiRequest('/auth/me/')
      .then((u) => {
        setUser(u);
        return loadAll();
      })
      .catch(() => setToken(''))
      .finally(() => setCheckingAuth(false));
  }, []);

  useEffect(() => {
    if (!user || !selectedExpId) return;
    apiRequest(`/anomalies/records/?experiment=${selectedExpId}`).then(setAnomalyRecords).catch(() => {});
  }, [user, selectedExpId]);

  async function handleLogout() {
    try { await apiRequest('/auth/logout/', { method: 'POST' }); } catch {}
    setToken('');
    setUser(null);
  }

  async function handleCreateAsset(e) {
    e.preventDefault();
    setActiveMsg('');
    try {
      await apiRequest('/assets/', {
        method: 'POST',
        body: JSON.stringify({ ...assetForm, criticality: Number(assetForm.criticality) }),
      });
      setAssetForm({ name: '', asset_type: 'server', environment: 'production', criticality: 3 });
      setAssets(await apiRequest('/assets/'));
      setActiveMsg('Asset added.');
    } catch (err) {
      setActiveMsg(err.message);
    }
  }

  async function handleImportCsv(e) {
    e.preventDefault();
    setImportMsg('');
    try {
      const res = await apiRequest('/vulnerabilities/import/', {
        method: 'POST',
        body: JSON.stringify({ csv_text: csvText }),
      });
      setImportMsg(`Imported: created=${res.created}, updated=${res.updated}.`);
      setCsvText('');
      setVulns(await apiRequest('/vulnerabilities/'));
      setAssets(await apiRequest('/assets/'));
    } catch (err) {
      const details = err.data?.errors?.map((x) => `Row ${x.row}: ${x.error}`).join('; ');
      setImportMsg(details || err.message);
    }
  }

  async function handleUpdateVulnStatus(id, status) {
    await apiRequest(`/vulnerabilities/${id}/`, { method: 'PATCH', body: JSON.stringify({ status }) });
    setVulns(await apiRequest('/vulnerabilities/'));
  }

  async function handleUpdateAnomalyReview(id, review_status) {
    await apiRequest(`/anomalies/records/${id}/`, { method: 'PATCH', body: JSON.stringify({ review_status }) });
    setAnomalyRecords(await apiRequest(`/anomalies/records/?experiment=${selectedExpId}`));
  }

  async function handleAskRag(e) {
    e.preventDefault();
    const res = await apiRequest('/knowledge/ask/', {
      method: 'POST',
      body: JSON.stringify({ question, top_k: 3 }),
    });
    setRagResult(res);
  }

  async function handleRunGa(e) {
    e.preventDefault();
    setActiveMsg('');
    try {
      await apiRequest('/optimization/run/', {
        method: 'POST',
        body: JSON.stringify({
          name: optConfig.name,
          budget_hours: Number(optConfig.budget_hours),
          random_seed: Number(optConfig.random_seed),
          fitness_weights: {
            severity: Number(optConfig.w_severity),
            asset_criticality: Number(optConfig.w_criticality),
            business_impact: Number(optConfig.w_impact),
          },
        }),
      });
      setPlans(await apiRequest('/optimization/plans/'));
      setActiveMsg('Generated new GA remediation plan.');
    } catch (err) {
      setActiveMsg(err.message);
    }
  }

  if (checkingAuth) return <div className="login-shell muted">Loading CyberLens AI...</div>;
  if (!user) return <LoginView onLogin={(u) => { setUser(u); loadAll(); }} />;

  const canWrite = user.role === 'admin' || user.role === 'analyst';
  const cyberExperiments = experiments.filter((e) => e.experiment_type !== 'autoencoder_digits');
  const digitExperiments = experiments.filter((e) => e.experiment_type === 'autoencoder_digits');
  const openFindings = vulns.filter((v) => v.status === 'open' || v.status === 'in_progress');
  const sevCounts = ['critical', 'high', 'medium', 'low'].map((s) => ({
    severity: s.toUpperCase(),
    count: openFindings.filter((v) => v.severity === s).length,
  }));
  const expChartData = cyberExperiments.map((e) => ({
    name: e.name,
    F1: e.metrics?.f1 ?? 0,
    'PR-AUC': e.metrics?.pr_auc ?? 0,
    Sparsity: e.metrics?.latent_near_zero_ratio ?? 0,
  }));
  const latestPlan = plans[0];

  return (
    <div className="layout">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-dot"><Cpu size={16} /></div>
          <span>CyberLens AI</span>
        </div>
        {TABS.map(({ id, label, icon: Icon }) => (
          <button key={id} className={`nav-btn ${tab === id ? 'active' : ''}`} onClick={() => setTab(id)}>
            <Icon size={16} />
            {label}
          </button>
        ))}
        <div className="sidebar-footer">
          <div><strong>{user.username}</strong> ({user.role})</div>
          <button className="nav-btn" style={{ padding: '6px 0', marginTop: 6 }} onClick={handleLogout}>
            <LogOut size={15} /> Sign out
          </button>
        </div>
      </aside>

      <main className="main">
        <div className="banner">
          <AlertTriangle size={16} />
          <span>
            <strong>Decision-support & learning tool:</strong> Anomaly scores are statistical deviations — not proof of an attack.
            AI-assisted RAG answers and GA plans require human review before any security action.
          </span>
        </div>

        {tab === 'overview' && (
          <>
            <h1>Security Overview</h1>
            <p className="subtitle">Consolidated defensive monitoring, findings, knowledge grounding, and model metrics.</p>
            <div className="grid-4">
              <div className="card"><div className="kpi-label">Managed Assets</div><div className="kpi-value">{assets.length}</div><div className="kpi-note">Authorized inventory</div></div>
              <div className="card"><div className="kpi-label">Open Findings</div><div className="kpi-value">{openFindings.length}</div><div className="kpi-note">Across {vulns.length} total records</div></div>
              <div className="card"><div className="kpi-label">ML Experiments</div><div className="kpi-value">{experiments.length}</div><div className="kpi-note">{digitExperiments.length} digits · {cyberExperiments.length} cyber</div></div>
              <div className="card"><div className="kpi-label">Approved Docs (RAG)</div><div className="kpi-value">{docs.filter((d) => d.is_approved).length}</div><div className="kpi-note">{plans.length} saved GA plans</div></div>
            </div>
            <div className="grid-2">
              <div className="card">
                <h2>Open Findings by Severity</h2>
                <ResponsiveContainer width="100%" height={250}>
                  <BarChart data={sevCounts}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#243352" />
                    <XAxis dataKey="severity" stroke="#93a4c3" />
                    <YAxis allowDecimals={false} stroke="#93a4c3" />
                    <Tooltip contentStyle={{ background: '#111a2e', border: '1px solid #243352' }} />
                    <Bar dataKey="count" fill="#38bdf8" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
              <div className="card">
                <h2>Autoencoder Variant Comparison (Held-Out Test)</h2>
                <ResponsiveContainer width="100%" height={250}>
                  <BarChart data={expChartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#243352" />
                    <XAxis dataKey="name" stroke="#93a4c3" />
                    <YAxis domain={[0, 1]} stroke="#93a4c3" />
                    <Tooltip contentStyle={{ background: '#111a2e', border: '1px solid #243352' }} />
                    <Legend />
                    <Bar dataKey="F1" fill="#38bdf8" />
                    <Bar dataKey="PR-AUC" fill="#14b8a6" />
                    <Bar dataKey="Sparsity" fill="#f59e0b" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </>
        )}

        {tab === 'assets' && (
          <>
            <h1>Asset Inventory</h1>
            <p className="subtitle">Explicitly authorized assets and criticality scores used for risk prioritization.</p>
            {canWrite && (
              <form className="card" style={{ marginBottom: 18 }} onSubmit={handleCreateAsset}>
                <h2>Add Asset</h2>
                <div className="row-form">
                  <div><label>Name</label><input value={assetForm.name} onChange={(e) => setAssetForm({ ...assetForm, name: e.target.value })} placeholder="web-portal-02" required /></div>
                  <div><label>Type</label>
                    <select value={assetForm.asset_type} onChange={(e) => setAssetForm({ ...assetForm, asset_type: e.target.value })}>
                      <option value="server">server</option><option value="web_app">web_app</option><option value="database">database</option>
                      <option value="network_device">network_device</option><option value="workstation">workstation</option><option value="other">other</option>
                    </select>
                  </div>
                  <div><label>Environment</label>
                    <select value={assetForm.environment} onChange={(e) => setAssetForm({ ...assetForm, environment: e.target.value })}>
                      <option value="production">production</option><option value="staging">staging</option><option value="lab">lab</option><option value="academic">academic</option>
                    </select>
                  </div>
                  <div><label>Criticality (1–5)</label><input type="number" min="1" max="5" value={assetForm.criticality} onChange={(e) => setAssetForm({ ...assetForm, criticality: e.target.value })} /></div>
                  <button className="btn" type="submit">Add Asset</button>
                </div>
                {activeMsg && <div className="ok-text">{activeMsg}</div>}
              </form>
            )}
            <div className="card">
              <table>
                <thead><tr><th>Name</th><th>Type</th><th>Environment</th><th>Criticality</th><th>Open Findings</th><th>Owner</th></tr></thead>
                <tbody>
                  {assets.map((a) => (
                    <tr key={a.id}>
                      <td className="mono">{a.name}</td><td>{a.asset_type}</td><td>{a.environment}</td>
                      <td>{a.criticality}/5</td><td>{a.open_findings_count}</td><td>{a.owner_group}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}

        {tab === 'vulns' && (
          <>
            <h1>Vulnerability Findings</h1>
            <p className="subtitle">Imported findings are not proof of active exploitability — review applicability before acting.</p>
            {canWrite && (
              <form className="card" style={{ marginBottom: 18 }} onSubmit={handleImportCsv}>
                <h2>Import Authorized CSV Rows</h2>
                <textarea rows={3} placeholder="external_ref,title,asset_name,asset_type,environment,criticality,severity,cvss_like_score,business_impact,estimated_hours,status" value={csvText} onChange={(e) => setCsvText(e.target.value)} />
                <div style={{ marginTop: 10 }}><button className="btn" type="submit">Validate & Import CSV</button></div>
                {importMsg && <div className="ok-text">{importMsg}</div>}
              </form>
            )}
            <div className="card" style={{ overflowX: 'auto' }}>
              <table>
                <thead><tr><th>Ref</th><th>Title</th><th>Asset</th><th>Severity</th><th>CVSS</th><th>Impact</th><th>Est. Hrs</th><th>Depends On</th><th>Status</th></tr></thead>
                <tbody>
                  {vulns.map((v) => (
                    <tr key={v.id}>
                      <td className="mono">{v.external_ref || '—'}</td>
                      <td>{v.title}</td>
                      <td className="mono">{v.asset_name}</td>
                      <td><SevBadge severity={v.severity} /></td>
                      <td>{v.cvss_like_score}</td>
                      <td>{v.business_impact}</td>
                      <td>{v.estimated_hours}h</td>
                      <td className="mono">{v.depends_on_ref || '—'}</td>
                      <td>
                        {canWrite ? (
                          <select value={v.status} onChange={(e) => handleUpdateVulnStatus(v.id, e.target.value)}>
                            <option value="open">open</option><option value="in_progress">in_progress</option>
                            <option value="mitigated">mitigated</option><option value="accepted_risk">accepted_risk</option><option value="false_positive">false_positive</option>
                          </select>
                        ) : v.status}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}

        {tab === 'anomalies' && (
          <>
            <h1>Anomaly Detection & Sparsity Study</h1>
            <p className="subtitle">Strict train/val/test separation. Thresholds chosen on validation data only.</p>
            <div className="grid-2">
              <div className="card">
                <h2>Phase 1 — Digits Autoencoder (Foundation Exercise)</h2>
                <p className="muted" style={{ fontSize: '0.8rem' }}>Educational exercise only — NOT cybersecurity data.</p>
                <table>
                  <thead><tr><th>Bottleneck</th><th>Params</th><th>Val MSE</th><th>Test MSE</th><th>Train (s)</th></tr></thead>
                  <tbody>
                    {digitExperiments.map((e) => (
                      <tr key={e.id}>
                        <td>b={e.bottleneck_size}</td><td>{e.parameter_count}</td>
                        <td>{e.metrics?.best_val_mse?.toFixed(5)}</td><td>{e.metrics?.test_mse?.toFixed(5)}</td><td>{e.train_seconds}s</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <div className="card">
                <h2>Phase 2 — Cyber Anomaly Variants (Synthetic v1)</h2>
                <table>
                  <thead><tr><th>Model</th><th>Thr</th><th>F1</th><th>PR-AUC</th><th>ROC-AUC</th><th>FPR</th><th>Sparsity</th></tr></thead>
                  <tbody>
                    {cyberExperiments.map((e) => (
                      <tr key={e.id}>
                        <td className="mono">{e.name}</td><td>{e.threshold_value?.toFixed(3)}</td>
                        <td>{e.metrics?.f1}</td><td>{e.metrics?.pr_auc}</td><td>{e.metrics?.roc_auc}</td>
                        <td>{e.metrics?.false_positive_rate}</td><td>{e.metrics?.latent_near_zero_ratio}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
            <div className="card">
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 }}>
                <h2 style={{ margin: 0 }}>Flagged & Sampled Records for Human Review</h2>
                <select style={{ width: 220 }} value={selectedExpId} onChange={(e) => setSelectedExpId(e.target.value)}>
                  {cyberExperiments.map((e) => <option key={e.id} value={e.id}>{e.name} (thr={e.threshold_value})</option>)}
                </select>
              </div>
              <div style={{ overflowX: 'auto' }}>
                <table>
                  <thead><tr><th>Record</th><th>Error (MSE)</th><th>Flagged</th><th>Eval Label</th><th>Scenario</th><th>Review Status</th></tr></thead>
                  <tbody>
                    {anomalyRecords.slice(0, 25).map((r) => (
                      <tr key={r.id}>
                        <td className="mono">{r.record_ref}</td>
                        <td>{r.reconstruction_error.toFixed(4)}</td>
                        <td>{r.is_flagged ? <span className="badge badge-high">Flagged</span> : <span className="badge badge-muted">Below thr</span>}</td>
                        <td>{r.ground_truth_label}</td>
                        <td className="mono">{r.feature_summary?.scenario}</td>
                        <td>
                          {canWrite ? (
                            <select value={r.review_status} onChange={(e) => handleUpdateAnomalyReview(r.id, e.target.value)}>
                              <option value="unreviewed">unreviewed</option><option value="benign">benign</option>
                              <option value="needs_investigation">needs_investigation</option><option value="escalated">escalated</option>
                            </select>
                          ) : r.review_status}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </>
        )}

        {tab === 'rag' && (
          <>
            <h1>Security Knowledge Assistant (RAG)</h1>
            <p className="subtitle">Source-grounded answers from approved documents. Abstains explicitly when evidence is insufficient.</p>
            <div className="grid-2">
              <div className="card">
                <h2>Ask a Security Policy Question</h2>
                <form onSubmit={handleAskRag}>
                  <textarea rows={3} value={question} onChange={(e) => setQuestion(e.target.value)} required />
                  <div style={{ display: 'flex', gap: 8, marginTop: 10, flexWrap: 'wrap' }}>
                    <button className="btn" type="submit">Search Approved Docs</button>
                    <button className="btn btn-secondary" type="button" onClick={() => setQuestion('What is the cafeteria lunch menu on Friday?')}>Test Unsupported Question</button>
                  </div>
                </form>
                {ragResult && (
                  <div style={{ marginTop: 16 }}>
                    <div style={{ marginBottom: 8 }}>
                      {ragResult.grounded ? <span className="badge badge-ok">Grounded Answer</span> : <span className="badge badge-high">Insufficient Evidence (Abstained)</span>}
                    </div>
                    <p style={{ whiteSpace: 'pre-line', fontSize: '0.9rem' }}>{ragResult.answer}</p>
                    {ragResult.citations?.map((c, idx) => (
                      <div className="citation-card" key={idx}>
                        <strong>{c.document_title}</strong> — <span className="muted">{c.section} (chunk {c.chunk_index}, sim={c.similarity})</span>
                        <div style={{ marginTop: 4 }}>{c.excerpt}</div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
              <div className="card">
                <h2>Indexed Approved Documents ({docs.length})</h2>
                <table>
                  <thead><tr><th>Title</th><th>Type</th><th>Version</th><th>Chunks</th></tr></thead>
                  <tbody>
                    {docs.map((d) => (
                      <tr key={d.id}><td>{d.title}</td><td>{d.doc_type}</td><td>v{d.version_label}</td><td>{d.chunk_count}</td></tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </>
        )}

        {tab === 'optimizer' && (
          <>
            <h1>Remediation Optimizer (Genetic Algorithm)</h1>
            <p className="subtitle">Explores resource-aware remediation plans with dependency constraints and baseline comparisons.</p>
            {canWrite && (
              <form className="card" style={{ marginBottom: 18 }} onSubmit={handleRunGa}>
                <h2>Configure & Run GA Planner</h2>
                <div className="row-form">
                  <div><label>Plan Name</label><input value={optConfig.name} onChange={(e) => setOptConfig({ ...optConfig, name: e.target.value })} /></div>
                  <div><label>Budget (Hours)</label><input type="number" step="0.5" min="1" value={optConfig.budget_hours} onChange={(e) => setOptConfig({ ...optConfig, budget_hours: e.target.value })} /></div>
                  <div><label>Severity Weight</label><input type="number" step="0.05" value={optConfig.w_severity} onChange={(e) => setOptConfig({ ...optConfig, w_severity: e.target.value })} /></div>
                  <div><label>Criticality Weight</label><input type="number" step="0.05" value={optConfig.w_criticality} onChange={(e) => setOptConfig({ ...optConfig, w_criticality: e.target.value })} /></div>
                  <div><label>Impact Weight</label><input type="number" step="0.05" value={optConfig.w_impact} onChange={(e) => setOptConfig({ ...optConfig, w_impact: e.target.value })} /></div>
                  <div><label>Seed</label><input type="number" value={optConfig.random_seed} onChange={(e) => setOptConfig({ ...optConfig, random_seed: e.target.value })} /></div>
                  <button className="btn" type="submit">Run Optimizer</button>
                </div>
                {activeMsg && <div className="ok-text">{activeMsg}</div>}
              </form>
            )}
            {latestPlan && (
              <div className="card">
                <h2>{latestPlan.name}</h2>
                <div className="grid-4" style={{ marginBottom: 12 }}>
                  <div><div className="kpi-label">GA Fitness</div><div className="kpi-value" style={{ fontSize: '1.4rem' }}>{latestPlan.total_fitness}</div></div>
                  <div><div className="kpi-label">Severity-First Baseline</div><div className="kpi-value" style={{ fontSize: '1.4rem' }}>{latestPlan.baseline_severity_fitness}</div></div>
                  <div><div className="kpi-label">Risk/Effort Baseline</div><div className="kpi-value" style={{ fontSize: '1.4rem' }}>{latestPlan.baseline_ratio_fitness}</div></div>
                  <div><div className="kpi-label">Hours Used / Budget</div><div className="kpi-value" style={{ fontSize: '1.4rem' }}>{latestPlan.total_hours_used}h / {latestPlan.budget_hours}h</div></div>
                </div>
                <p className="muted" style={{ fontSize: '0.84rem' }}>{latestPlan.assumptions_summary}</p>
                <table>
                  <thead><tr><th>Order</th><th>Ref</th><th>Finding</th><th>Asset</th><th>Severity</th><th>Hours</th><th>Risk Score</th><th>Decision & Rationale</th></tr></thead>
                  <tbody>
                    {latestPlan.items.map((it) => (
                      <tr key={it.id}>
                        <td>{it.execution_order || '—'}</td>
                        <td className="mono">{it.external_ref}</td>
                        <td>{it.finding_title}</td>
                        <td className="mono">{it.asset_name}</td>
                        <td><SevBadge severity={it.severity} /></td>
                        <td>{it.estimated_hours}h</td>
                        <td>{it.risk_value}</td>
                        <td>
                          {it.selected ? <span className="badge badge-ok">Selected</span> : <span className="badge badge-muted">Deferred</span>}
                          <div className="muted" style={{ fontSize: '0.78rem', marginTop: 2 }}>{it.rationale}</div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </>
        )}
      </main>
    </div>
  );
}
