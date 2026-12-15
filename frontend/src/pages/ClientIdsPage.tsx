import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import axios from "axios";
import { useTranslation } from "../i18n.jsx";

interface Collaborateur {
  USR_MATRICULE: string;
  full_name: string;
  department: string;
  is_suspended: boolean;
  gpi_mean: number;
  gpi_slope_6m: number;
  trend_status: string;
  is_volatile: boolean;
  coef_variation: number;
  avg_assiduite: number;
  nb_retards: number;
  at_risk: number;
  profile_label: string;
  action_recommandee: string;
  has_anomaly: boolean;
  has_zscore_anomaly: boolean;
  has_forest_anomaly: boolean;
  anomaly_count: number;
}

interface Department {
  code: string;
  name: string;
}

const API_BASE = "http://localhost:8000";

function ClientIdsPage() {
  const { t } = useTranslation();
  const [collaborateurs, setCollaborateurs] = useState<Collaborateur[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState("");
  const [search, setSearch] = useState("");
  // Two INDEPENDENT filters (combined with AND): a person can be both
  // "En risque" and "Actif" — risk comes from the model, activity from
  // FLG_SUSPENDU in Oracle.
  const [activityFilter, setActivityFilter] = useState("");
  const [riskFilter, setRiskFilter] = useState("");
  const [anomalyFilter, setAnomalyFilter] = useState("");
  const [currentPage, setCurrentPage] = useState(1);
  const pageSize = 10;
  const navigate = useNavigate();

  const [showAddModal, setShowAddModal] = useState(false);
  const [editTarget, setEditTarget] = useState<Collaborateur | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<Collaborateur | null>(null);
  const [formError, setFormError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const [addForm, setAddForm] = useState({ USR_MATRICULE: "", name: "", email: "", department: "" });
  const [editForm, setEditForm] = useState({ email: "", phone_primary: "", phone_secondary: "" });
  const [departments, setDepartments] = useState<Department[]>([]);

  const fetchCollaborateurs = () => {
    setLoading(true);
    setLoadError("");
    axios.get(`${API_BASE}/api/collaborateurs/enriched`)
      .then(res => {
        setCollaborateurs(res.data);
        setLoading(false);
      })
      .catch((err) => {
        const status = err?.response?.status;
        setLoadError(status === 401
          ? t("dir.error.unauth")
          : t("dir.error.load"));
        setLoading(false);
      });
  };

  useEffect(() => {
    fetchCollaborateurs();
    // Department names come from the cached export (department_names.csv),
    // served by the backend so the add-form can show real names instead of codes.
    axios.get(`${API_BASE}/api/live/departments`)
      .then(res => setDepartments(res.data))
      .catch(() => setDepartments([]));
  }, []);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    let result = collaborateurs;
    if (q) {
      result = result.filter(c =>
        String(c.USR_MATRICULE).toLowerCase().includes(q) ||
        (c.full_name || "").toLowerCase().includes(q) ||
        (c.department || "").toLowerCase().includes(q) ||
        (c.profile_label || "").toLowerCase().includes(q) ||
        (c.trend_status || "").toLowerCase().includes(q)
      );
    }
    if (activityFilter) {
      result = result.filter(c =>
        activityFilter === "actif" ? !c.is_suspended : c.is_suspended
      );
    }
    if (riskFilter) {
      result = result.filter(c =>
        riskFilter === "risque" ? c.at_risk === 1 : c.at_risk !== 1
      );
    }
    // Anomaly filter: keep only employees flagged by the anomaly detection
    // (either method), or specifically by the z-score / Isolation-Forest method.
    if (anomalyFilter) {
      result = result.filter(c => {
        if (anomalyFilter === "anomalie") return !!c.has_anomaly;
        if (anomalyFilter === "zscore") return !!c.has_zscore_anomaly;
        if (anomalyFilter === "forest") return !!c.has_forest_anomaly;
        return false;
      });
    }
    return result;
  }, [collaborateurs, search, activityFilter, riskFilter, anomalyFilter]);

  const totalPages = Math.max(1, Math.ceil(filtered.length / pageSize));
  const currentItems = filtered.slice((currentPage - 1) * pageSize, currentPage * pageSize);

      // Live endpoints expect the raw numeric matricule. IDs are plain
  // numeric strings (e.g. "4302"), but extract digits as a safety net.
  const extractMatricule = (idValue: string) => {
    const match = String(idValue).match(/(\d+)/);
    return match ? match[1] : String(idValue);
  };

  const openAddModal = () => {
    setAddForm({ USR_MATRICULE: "", name: "", email: "", department: "" });
    setFormError("");
    setShowAddModal(true);
  };

  const submitAdd = async () => {
    if (!addForm.USR_MATRICULE || !addForm.name) {
      setFormError(t("dir.form.error.required"));
      return;
    }
    setSubmitting(true);
    setFormError("");
    try {
      await axios.post(`${API_BASE}/api/live/collaborateur`, {
        USR_MATRICULE: parseInt(addForm.USR_MATRICULE, 10),
        name: addForm.name,
        email: addForm.email || null,
        department: addForm.department || null,
      });
      setShowAddModal(false);
      fetchCollaborateurs();
    } catch (err: any) {
      setFormError(err?.response?.data?.detail || t("dir.form.error.add"));
    } finally {
      setSubmitting(false);
    }
  };

  const openEditModal = (c: Collaborateur) => {
    setEditTarget(c);
    setEditForm({ email: "", phone_primary: "", phone_secondary: "" });
    setFormError("");
  };

  const submitEdit = async () => {
    if (!editTarget) return;
    if (!editForm.email && !editForm.phone_primary && !editForm.phone_secondary) {
      setFormError(t("dir.form.error.onefield"));
      return;
    }
    setSubmitting(true);
    setFormError("");
    try {
      const payload: Record<string, string> = {};
      if (editForm.email) payload.email = editForm.email;
      if (editForm.phone_primary) payload.phone_primary = editForm.phone_primary;
      if (editForm.phone_secondary) payload.phone_secondary = editForm.phone_secondary;

      await axios.put(
        `${API_BASE}/api/live/collaborateur/${extractMatricule(editTarget.USR_MATRICULE)}`,
        payload
      );
      setEditTarget(null);
      fetchCollaborateurs();
    } catch (err: any) {
      setFormError(err?.response?.data?.detail || t("dir.form.error.edit"));
    } finally {
      setSubmitting(false);
    }
  };

  // Deactivate OR reactivate depending on the target's current state;
  // after deactivation the same button offers Reactivate.
  const confirmDeactivate = async () => {
    if (!deleteTarget) return;
    setSubmitting(true);
    try {
      const endpoint = deleteTarget.is_suspended ? "reactivate" : "deactivate";
      await axios.put(
        `${API_BASE}/api/live/collaborateur/${extractMatricule(deleteTarget.USR_MATRICULE)}/${endpoint}`
      );
      setDeleteTarget(null);
      fetchCollaborateurs();
    } catch (err: any) {
      const fallbackKey = deleteTarget.is_suspended
        ? "dir.form.error.reactivate"
        : "dir.form.error.deactivate";
      setFormError(err?.response?.data?.detail || t(fallbackKey));
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) return <div className="loading">{t("common.loading")}</div>;

  if (loadError) {
    return (
      <div className="loading" style={{ color: "#DC2626" }}>
        {loadError}
        <div style={{ marginTop: 12 }}>
          <button className="btn-primary" onClick={() => navigate("/login")}>{t("common.retry.login")}</button>
        </div>
      </div>
    );
  }

  return (
    <div className="client-ids-page">
      <div className="page-header">
        <div>
          <h1 className="page-title">{t("dir.title")}</h1>
          <p className="page-subtitle">{t("dir.subtitle")}</p>
        </div>
      </div>

      <div className="action-buttons">
        <button className="btn-primary" onClick={openAddModal}>+ {t("dir.add.employee")}</button>
      </div>

      <div className="toolbar">
        <input
          type="search"
          className="search-box"
          placeholder={t("dir.search")}
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <select
          className="filter-select"
          value={activityFilter}
          onChange={(e) => { setActivityFilter(e.target.value); setCurrentPage(1); }}
        >
          <option value="">{t("dir.filter.activity")}</option>
          <option value="actif">{t("dir.status.active")}</option>
          <option value="inactif">{t("dir.status.inactive")}</option>
        </select>
        <select
          className="filter-select"
          value={riskFilter}
          onChange={(e) => { setRiskFilter(e.target.value); setCurrentPage(1); }}
        >
          <option value="">{t("dir.filter.risk_level")}</option>
          <option value="risque">{t("dir.status.risk")}</option>
          <option value="non_risque">{t("dir.status.not_risk")}</option>
        </select>
        <select
          className="filter-select"
          value={anomalyFilter}
          onChange={(e) => { setAnomalyFilter(e.target.value); setCurrentPage(1); }}
        >
          <option value="">{t("dir.filter.anomaly_level")}</option>
          <option value="anomalie">{t("dir.filter.anomaly_any")}</option>
          <option value="zscore">{t("dir.filter.anomaly_zscore")}</option>
          <option value="forest">{t("dir.filter.anomaly_forest")}</option>
        </select>
      </div>

      <div className="table-container">
        <table className="data-table">
          <thead>
            <tr>
              <th>{t("dir.column.id")}</th>
              <th>{t("dir.column.name")}</th>
              <th>{t("dir.column.department")}</th>
              <th>{t("dir.column.profile")}</th>
              <th>{t("dir.column.trend")}</th>
              <th>{t("dir.column.gpi")}</th>
              <th>{t("dir.column.status")}</th>
              <th>{t("dir.column.actions")}</th>
            </tr>
          </thead>
          <tbody>
            {currentItems.map(c => (
              <tr key={c.USR_MATRICULE} onClick={() => navigate(`/collaborateur/${c.USR_MATRICULE}`)}>
                <td className="id-cell">{c.USR_MATRICULE}</td>
                <td className="name-cell">{c.full_name}</td>
                <td>{c.department}</td>
                <td>{c.profile_label}</td>
                <td>{c.trend_status || "?"}</td>
                <td className="score-cell"><span className="gpi-pill">{c.gpi_mean?.toFixed(0)}</span></td>
                <td>
                  {/* Both statuses shown TOGETHER: activity (Actif/Inactif from
                      Oracle FLG_SUSPENDU) and risk (En risque/Non en risque from
                      the model) — an employee can be both active and at risk. */}
                  <div className="status-cell">
                    <span className={`status-badge ${c.is_suspended ? 'inactive' : 'active'}`}>
                      {c.is_suspended ? t("dir.status.inactive") : t("dir.status.active")}
                    </span>
                    <span className={`status-badge ${c.at_risk === 1 ? 'risk' : 'not-risk'}`}>
                      {c.at_risk === 1 ? t("dir.status.risk") : t("dir.status.not_risk")}
                    </span>
                  </div>
                </td>
                <td className="actions-cell">
                  <div className="actions-cell-inner">
                  <button className="icon-btn" onClick={(e) => { e.stopPropagation(); openEditModal(c); }} title={t("dir.edit")}>
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                      <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7" />
                      <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z" />
                    </svg>
                  </button>
                  <button className="icon-btn" onClick={(e) => { e.stopPropagation(); navigate(`/collaborateur/${c.USR_MATRICULE}`); }} title={t("dir.view")}>
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                      <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z" />
                      <circle cx="12" cy="12" r="3" />
                    </svg>
                  </button>
                  {c.is_suspended ? (
                    <button className="icon-btn" onClick={(e) => { e.stopPropagation(); setDeleteTarget(c); }} title={t("dir.reactivate")}>
                      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                        <polyline points="1 4 1 10 7 10" />
                        <path d="M3.51 15a9 9 0 1 0 2.13-9.36L1 10" />
                      </svg>
                    </button>
                  ) : (
                    <button className="icon-btn delete" onClick={(e) => { e.stopPropagation(); setDeleteTarget(c); }} title={t("dir.deactivate")}>
                      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                        <circle cx="12" cy="12" r="10" />
                        <line x1="15" y1="9" x2="9" y2="15" />
                        <line x1="9" y1="9" x2="15" y2="15" />
                      </svg>
                    </button>
                  )}
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="pagination">
        <button className="page-btn" onClick={() => setCurrentPage(p => Math.max(1, p - 1))} disabled={currentPage === 1}>«</button>
        <span className="page-info">{t("dir.page")} {currentPage} / {totalPages}</span>
        <button className="page-btn" onClick={() => setCurrentPage(p => Math.min(totalPages, p + 1))} disabled={currentPage === totalPages}>»</button>
      </div>

      {showAddModal && (
        <div className="modal-overlay" onClick={() => setShowAddModal(false)}>
          <div className="modal-box" onClick={(e) => e.stopPropagation()}>
            <h3>{t("dir.modal.add.title")}</h3>
            {formError && <p className="modal-error">{formError}</p>}
            <div className="field">
              <label>{t("dir.form.matricule")}</label>
              <input value={addForm.USR_MATRICULE} onChange={(e) => setAddForm({ ...addForm, USR_MATRICULE: e.target.value })} />
            </div>
            <div className="field">
              <label>{t("dir.form.name")}</label>
              <input value={addForm.name} onChange={(e) => setAddForm({ ...addForm, name: e.target.value })} />
            </div>
            <div className="field">
              <label>{t("dir.form.email")}</label>
              <input value={addForm.email} onChange={(e) => setAddForm({ ...addForm, email: e.target.value })} />
            </div>
            <div className="field">
              <label>{t("dir.form.department")}</label>
              <select value={addForm.department} onChange={(e) => setAddForm({ ...addForm, department: e.target.value })}>
                <option value="">—</option>
                {departments.map(d => (
                  <option key={d.code} value={d.name}>{d.name}</option>
                ))}
              </select>
            </div>
            <div className="modal-actions">
              <button className="btn-secondary" onClick={() => setShowAddModal(false)} disabled={submitting}>{t("dir.cancel")}</button>
              <button className="btn-primary" onClick={submitAdd} disabled={submitting}>{submitting ? t("dir.submitting") : t("dir.save")}</button>
            </div>
          </div>
        </div>
      )}

      {editTarget && (
        <div className="modal-overlay" onClick={() => setEditTarget(null)}>
          <div className="modal-box" onClick={(e) => e.stopPropagation()}>
            <h3>{t("dir.modal.edit.title")} : {editTarget.USR_MATRICULE}</h3>
            <p style={{ fontSize: 13, color: "var(--ink-soft)", marginBottom: 12 }}>
              {t("dir.contact.locked")}
            </p>
            {formError && <p className="modal-error">{formError}</p>}
            <div className="field">
              <label>{t("dir.form.email")}</label>
              <input placeholder={t("dir.form.leaveblank")} value={editForm.email} onChange={(e) => setEditForm({ ...editForm, email: e.target.value })} />
            </div>
            <div className="field">
              <label>{t("dir.form.phone")}</label>
              <input placeholder={t("dir.form.leaveblank")} value={editForm.phone_primary} onChange={(e) => setEditForm({ ...editForm, phone_primary: e.target.value })} />
            </div>
            <div className="field">
              <label>{t("dir.form.phone2")}</label>
              <input placeholder={t("dir.form.leaveblank")} value={editForm.phone_secondary} onChange={(e) => setEditForm({ ...editForm, phone_secondary: e.target.value })} />
            </div>
            <div className="modal-actions">
              <button className="btn-secondary" onClick={() => setEditTarget(null)} disabled={submitting}>{t("dir.cancel")}</button>
              <button className="btn-primary" onClick={submitEdit} disabled={submitting}>{submitting ? t("dir.submitting") : t("dir.save")}</button>
            </div>
          </div>
        </div>
      )}

      {deleteTarget && (
        <div className="modal-overlay" onClick={() => setDeleteTarget(null)}>
          <div className="modal-box" onClick={(e) => e.stopPropagation()}>
            <h3>{t(deleteTarget.is_suspended ? "dir.modal.reactivate.title" : "dir.modal.deactivate.title")} : {deleteTarget.USR_MATRICULE}</h3>
            <p>{t(deleteTarget.is_suspended ? "dir.modal.reactivate.text" : "dir.modal.delete.reversible")}</p>
            {formError && <p className="modal-error">{formError}</p>}
            <div className="modal-actions">
              <button className="btn-secondary" onClick={() => setDeleteTarget(null)} disabled={submitting}>{t("dir.cancel")}</button>
              <button className="btn-primary" onClick={confirmDeactivate} disabled={submitting}>
                {submitting ? t("dir.submitting") : t(deleteTarget.is_suspended ? "dir.reactivate" : "dir.deactivate")}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default ClientIdsPage;
