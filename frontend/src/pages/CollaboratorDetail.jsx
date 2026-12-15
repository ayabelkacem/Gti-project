import { useEffect, useState } from "react";
import { useParams, useNavigate, Link } from "react-router-dom";
import axios from "axios";
import { useTranslation } from "../i18n.jsx";
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from "recharts";

function badgeClass(profile) {
  if (profile === "? Risque") return "risque";
  if (profile === "Stables en D?clin") return "declin";
  if (profile === "Instables ? Potentiel") return "potentiel";
  return "stable";
}

function CollaboratorDetail() {
  const { matricule } = useParams();
  const navigate = useNavigate();
  const { t } = useTranslation();
  const [allIds, setAllIds] = useState([]);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState(null);

  const [liveData, setLiveData] = useState(null);
  const [liveLoading, setLiveLoading] = useState(true);
  const [liveError, setLiveError] = useState(null);

  const numericMatricule = matricule ? parseInt(matricule, 10) : null;

  useEffect(() => {
    axios.get("http://localhost:8000/api/collaborateurs")
      .then(res => {
        const ids = res.data.map(c => c.USR_MATRICULE).sort((a, b) => {
          return parseInt(a, 10) - parseInt(b, 10);
        });
        setAllIds(ids);
        if (!matricule && ids.length > 0) {
          navigate(`/collaborateur/${ids[0]}`, { replace: true });
        }
      })
      .catch(err => console.error("Failed to load collaborateur ids:", err));
  }, [matricule, navigate]);

  useEffect(() => {
    if (!numericMatricule) {
      // Unknown / non-numeric matricule: don't stay stuck on "Loading".
      setLoading(false);
      setLoadError(t("collab.error.load"));
      return;
    }
    setLoadError(null);
    setLoading(true);
    axios.get(`http://localhost:8000/api/collaborateur/${numericMatricule}`)
      .then(res => {
        setData(res.data);
        setLoading(false);
      })
      .catch(err => {
        console.error(err);
        setLoading(false);
        setLoadError(err.response && err.response.status === 401
          ? t("collab.error.unauth")
          : t("collab.error.load"));
      });
  }, [numericMatricule]);

  useEffect(() => {
    if (!numericMatricule) return;
    setLiveLoading(true);
    setLiveError(null);
    axios.get(`http://localhost:8000/api/live/collaborateur/${numericMatricule}`)
      .then(res => {
        setLiveData(res.data);
        setLiveLoading(false);
      })
      .catch(err => {
        console.error(err);
        setLiveError(t("collab.live.error"));
        setLiveLoading(false);
      });
  }, [numericMatricule]);

  // Edit + activate/deactivate were removed from this card — they are already
  // available in the employee directory (ClientIdsPage). Responsable + status
  // + read-only contact info are still shown below.

  if (loading) return <div className="loading">{t("common.loading")}</div>;

  if (loadError || !data) {
    return (
      <div className="loading" style={{ color: "#DC2626" }}>
        {loadError || t("collab.error.unavailable")}
      </div>
    );
  }

  const riskProb = typeof data.risk_probability === "number" ? data.risk_probability : 0.5;
  const riskPct = Math.round(riskProb * 100);
  const riskColor = riskPct >= 70 ? "#DC2626" : riskPct >= 40 ? "#D97706" : "#059669";
  const slope = typeof data.gpi_slope_6m === "number" ? data.gpi_slope_6m : 0;
  const gpiMean = typeof data.gpi_mean === "number" ? data.gpi_mean : 0;
  const predictedGpi = gpiMean ? (gpiMean + slope).toFixed(1) : "?";
  const currentGpi = gpiMean ? gpiMean.toFixed(1) : "?";

  return (
    <div className="collab-detail">
      <Link to="/dashboard" className="back-link">{t("collab.back")}</Link>
      <div className="collab-selector">
        <label htmlFor="collab-select">{t("collab.select")}</label>
        <select id="collab-select" value={matricule} onChange={(e) => navigate(`/collaborateur/${e.target.value}`)}>
          {allIds.map(id => <option key={id} value={id}>{id}</option>)}
        </select>
      </div>

      {/* Header / hero card */}
      <div className="collab-hero">
        <div className="collab-hero-left">
          <div className="collab-hero-info">
            <h2>
              {data.USR_MATRICULE}
              {data.full_name ? <span className="collab-hero-name"> — {data.full_name}</span> : null}
            </h2>
            <div className="profile-badges">
              <span className={`badge ${badgeClass(data.profile_label)}`}>{data.profile_label}</span>
              {data.is_volatile && <span className="badge declin">{t("collab.anomaly")}</span>}
              {liveData && liveData.FLG_SUSPENDU === 1 && (
                <span className="badge declin">{t("collab.disabled")}</span>
              )}
              {liveData && liveData.FLG_SUSPENDU === 0 && (
                <span className="badge stable">{t("collab.active")}</span>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Charts row */}
      <div className="detail-charts">
        <div className="card chart-card">
          <div className="chart-header">
            <h3 className="chart-title">{t("collab.chart.gpi")}</h3>
            <span className="chart-period">{t("collab.chart.period")}</span>
          </div>
          {data.gpi_history && data.gpi_history.length > 0 ? (
            <ResponsiveContainer width="100%" height={240}>
              <LineChart data={data.gpi_history} margin={{ top: 8, right: 12, left: -16, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--line)" />
                <XAxis dataKey="label" tick={{ fontSize: 11, fill: "var(--ink-faint)" }} tickLine={false} axisLine={false} />
                <YAxis tick={{ fontSize: 11, fill: "var(--ink-faint)" }} tickLine={false} axisLine={false} />
                <Tooltip contentStyle={{ borderRadius: 12, border: "1px solid var(--line)", fontSize: 13 }} />
                <Line type="monotone" dataKey="value" name={t("collab.metric.gpi.now")}
                  stroke="#4F46E5" strokeWidth={3} dot={{ r: 4, fill: "#4F46E5" }} activeDot={{ r: 6 }} />
              </LineChart>
            </ResponsiveContainer>
          ) : (
            <p className="chart-empty">{t("collab.chart.empty")}</p>
          )}
        </div>

        <div className="card chart-card">
          <div className="chart-header">
            <h3 className="chart-title">{t("collab.chart.charge")}</h3>
            <span className="chart-period">{t("collab.chart.period")}</span>
          </div>
          {data.charge_history && data.charge_history.length > 0 ? (
            <ResponsiveContainer width="100%" height={240}>
              <LineChart data={data.charge_history} margin={{ top: 8, right: 12, left: -16, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--line)" />
                <XAxis dataKey="label" tick={{ fontSize: 11, fill: "var(--ink-faint)" }} tickLine={false} axisLine={false} />
                <YAxis tick={{ fontSize: 11, fill: "var(--ink-faint)" }} tickLine={false} axisLine={false} />
                <Tooltip contentStyle={{ borderRadius: 12, border: "1px solid var(--line)", fontSize: 13 }} />
                <Line type="monotone" dataKey="value" name={t("collab.chart.charge")}
                  stroke="#10B981" strokeWidth={3} dot={{ r: 4, fill: "#10B981" }} activeDot={{ r: 6 }} />
              </LineChart>
            </ResponsiveContainer>
          ) : (
            <p className="chart-empty">{t("collab.chart.empty")}</p>
          )}
        </div>

        <div className="card chart-card">
          <div className="chart-header">
            <h3 className="chart-title">{t("collab.chart.presence")}</h3>
            <span className="chart-period">{t("collab.chart.period")}</span>
          </div>
          {data.assiduite_history && data.assiduite_history.length > 0 ? (
            <ResponsiveContainer width="100%" height={240}>
              <LineChart data={data.assiduite_history} margin={{ top: 8, right: 12, left: -16, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--line)" />
                <XAxis dataKey="label" tick={{ fontSize: 11, fill: "var(--ink-faint)" }} tickLine={false} axisLine={false} />
                <YAxis tick={{ fontSize: 11, fill: "var(--ink-faint)" }} tickLine={false} axisLine={false} />
                <Tooltip contentStyle={{ borderRadius: 12, border: "1px solid var(--line)", fontSize: 13 }} />
                <Line type="monotone" dataKey="value" name={t("collab.chart.presence")}
                  stroke="#F59E0B" strokeWidth={3} dot={{ r: 4, fill: "#F59E0B" }} activeDot={{ r: 6 }} />
              </LineChart>
            </ResponsiveContainer>
          ) : (
            <p className="chart-empty">{t("collab.chart.empty")}</p>
          )}
        </div>
      </div>
      <div className="detail-grid">
        <div>
          <div className="card">
            <h3>{t("collab.reco.title")}</h3>
            <div className="sub">{t("collab.reco.sub")}</div>
            <div className="reco-list">
              {data.recommandations && data.recommandations.length > 0 ? (
                data.recommandations.map((reco, i) => (
                  <div className="reco-item" key={i}>
                    <div className="reco-dot"></div>
                    <div className="reco-text">
                      <div className="t">{reco.action}</div>
                      <div className="why">{t("collab.reco.triggered")} {reco.raison}</div>
                    </div>
                  </div>
                ))
              ) : (
                <div className="reco-item">
                  <div className="reco-dot"></div>
                  <div className="reco-text">
                    <div className="t">{data.action_recommandee || t("collab.reco.none")}</div>
                    <div className="why">{t("collab.reco.action")}</div>
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>

        <div>
          <div className="card">
            <h3>{t("collab.forecast.title")}</h3>
            <div className="sub">{t("collab.pred.sub")}</div>
            <div className="predict-box">
              <div className="predict-num">
                <div className="big">{currentGpi}</div>
                <div className="lbl">{t("collab.metric.gpi.now")}</div>
              </div>
              <div className="arrow">&#8594;</div>
              <div className="predict-num">
                <div className="big" style={{ color: riskColor }}>{predictedGpi}</div>
                <div className="lbl">{t("collab.forecast")}</div>
              </div>
              <div className="range-note">{t("collab.risk.prob")} : {riskPct}%</div>
            </div>
          </div>

          <div className="card">
            <h3>{t("collab.live.title")}</h3>
            <div className="sub">{t("collab.live.sub")}</div>

            {liveLoading && <p>{t("collab.live.loading")}</p>}
            {liveError && <p style={{ color: "#DC2626" }}>{liveError}</p>}

            {liveData && !liveLoading && (
              <>
                <div className="metric-row">
                  <span>{t("collab.live.manager")}</span>
                  <span className="v">{liveData.MANAGER_NAME || t("collab.no.assign")}</span>
                </div>
                <div className="metric-row">
                  <span>{t("collab.live.status")}</span>
                  <span className="v">{liveData.FLG_SUSPENDU === 0 ? t("collab.active") : t("collab.disabled")}</span>
                </div>

                <div className="metric-row">
                  <span>{t("collab.live.email")}</span>
                  <span className="v">{liveData.MAIL_1 || "—"}</span>
                </div>
                <div className="metric-row">
                  <span>{t("collab.live.phone1")}</span>
                  <span className="v">{liveData.TEL_1 || "—"}</span>
                </div>
                <div className="metric-row">
                  <span>{t("collab.live.phone2")}</span>
                  <span className="v">{liveData.TEL_2 || "—"}</span>
                </div>
              </>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

export default CollaboratorDetail;
