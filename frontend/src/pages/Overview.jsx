import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import axios from "axios";
import { useTranslation } from "../i18n.jsx";

function Overview() {
  const [collaborateurs, setCollaborateurs] = useState([]);
  const [riskData, setRiskData] = useState([]);
  const [analytics, setAnalytics] = useState(null);
  const [loading, setLoading] = useState(true);
    const [loadError, setLoadError] = useState(null);
  const { t } = useTranslation();
  const navigate = useNavigate();

  // Model feature names (avg_gpi_3m, current_gpi...) -> plain-language
  // labels via translations; unknown factors fall back to the raw name.
  const factorLabel = (factor) => {
    const key = `factor.${factor}`;
    const translated = t(key);
    return translated === key ? factor : translated;
  };

  const loadData = () => {
    setLoading(true);
    setLoadError(null);
    Promise.all([
      axios.get("http://localhost:8000/api/collaborateurs"),
      axios.get("http://localhost:8000/api/risk"),
      axios.get("http://localhost:8000/api/analytics")
    ])
      .then(([collabRes, riskRes, analyticsRes]) => {
        const sorted = [...collabRes.data].sort(
          (a, b) => b.risk_probability - a.risk_probability
        );
        setCollaborateurs(sorted);
        setRiskData((riskRes.data && riskRes.data.top_drivers) || []);
        setAnalytics(analyticsRes.data || null);
        setLoading(false);
      })
      .catch((err) => {
        const status = err.response && err.response.status;
        setLoading(false);
        setLoadError(status === 401
          ? t("dash.error.expired")
          : t("dash.error.general"));
      });
  };

  useEffect(() => {
    loadData();
  }, []);

  const badgeClass = (profile) => {
    if (profile === "À Risque") return "risque";
    if (profile === "Stables en Déclin") return "declin";
    if (profile === "Instables à Potentiel") return "potentiel";
    return "stable";
  };

  if (loading)
    return (
      <main>
        <p className="loading">{t("common.loading")}</p>
      </main>
    );

  if (loadError)
    return (
      <main>
        <div className="loading" style={{ color: "#DC2626" }}>
          {loadError}
          <div style={{ marginTop: 12 }}>
            <button className="btn-primary" onClick={() => navigate("/login")}>{t("common.retry.login")}</button>
          </div>
        </div>
      </main>
    );

  const nAtRisk = collaborateurs.filter((c) => c.predicted_risk === 1 || c.at_risk === 1).length;
  const avgGpi = (collaborateurs.reduce((sum, c) => sum + (c.gpi_mean || 0), 0) / collaborateurs.length).toFixed(1);
  const nCollaborateurs = collaborateurs.length;

  const attentionCases = collaborateurs.slice(0, 4);
  const sortedByGpi = [...collaborateurs].sort((a, b) => (b.gpi_mean || 0) - (a.gpi_mean || 0));
  const top5 = sortedByGpi.slice(0, 5);
  const bottom5 = sortedByGpi.slice(-5).reverse();

      // IDs from the backend are plain numeric strings (e.g. "4302").
  const formatId = (id) => String(id);

  // Short, numeric-only label — used just for tight spaces like the chart's
  // x-axis. Everywhere else keeps showing formatId(...) in full.
  const shortId = (id) => {
    const match = String(id).match(/(\d+)/);
    return match ? match[1] : String(id);
  };

  // "id - name" label used wherever an employee is referenced outside the
  // directory table (ClientIdsPage keeps a dedicated ID + Name column).
  // The backend now supplies full_name for /api/collaborateurs.
  const employeeLabel = (c) =>
    c && c.full_name
      ? `${formatId(c.USR_MATRICULE)} - ${c.full_name}`
      : formatId(c.USR_MATRICULE);

  // ---- Real derived metrics ----
  const avgAttend = collaborateurs.length
    ? (collaborateurs.reduce((sum, c) => sum + (c.avg_assiduite || 0), 0) / collaborateurs.length).toFixed(1)
    : "0.0";

  const gpiChange = (() => {
    const vals = collaborateurs.filter((c) => c.gpi_start && c.gpi_end);
    if (!vals.length) return "0.0";
    const startAvg = vals.reduce((a, c) => a + (c.gpi_start || 0), 0) / vals.length;
    const endAvg = vals.reduce((a, c) => a + (c.gpi_end || 0), 0) / vals.length;
    return startAvg ? (((endAvg - startAvg) / startAvg) * 100).toFixed(1) : "0.0";
  })();

  const accuracy = analytics && analytics.cv_accuracy != null
    ? analytics.cv_accuracy.toFixed(1)
    : (analytics && analytics.prediction_quality != null ? analytics.prediction_quality.toFixed(1) : "—");

  // ---- Real Performance Prediction chart (top 12 by GPI) ----
  const chartColabs = [...collaborateurs].sort((a, b) => (b.gpi_mean || 0) - (a.gpi_mean || 0)).slice(0, 12);
  const cValues = chartColabs.flatMap((c) => [c.gpi_mean || 0, c.gpi_end || 0]);
  const cMax = Math.max(...cValues, 60);
  const cMin = Math.min(...cValues, 60);
  const CH_W = 558, CH_H = 200, PAD = 30, BASE = CH_H - PAD;
  const scaleY = (v) => PAD + ((cMax - v) / (cMax - cMin || 1)) * (BASE - PAD);
  const stepX = (CH_W - PAD - 30) / Math.max(1, chartColabs.length - 1);
  const px = (i) => PAD + i * stepX;
  const primaryPts = chartColabs.map((c, i) => `${px(i)},${scaleY(c.gpi_mean || 0).toFixed(1)}`).join(" ");
  const secondaryPts = chartColabs.map((c, i) => `${px(i)},${scaleY(c.gpi_end || c.gpi_mean || 0).toFixed(1)}`).join(" ");
  const lineD = "M" + primaryPts.replace(/ /g, " L");
  const secondaryD = "M" + secondaryPts.replace(/ /g, " L");
  const areaD = `M${px(0)},${BASE} L` + primaryPts.replace(/ /g, " L") + ` L${px(chartColabs.length - 1)},${BASE} Z`;

  // ---- Real GLOBAL INDEX sparkline (percentiles of GPI) ----
  const sortedGpi = collaborateurs.map((c) => c.gpi_mean || 0).sort((a, b) => a - b);
  const SP_W = 318, SP_H = 54;
  const sparkPts = [0, 1, 2, 3, 4, 5].map((i) =>
    sortedGpi[Math.min(sortedGpi.length - 1, Math.floor(i * (sortedGpi.length - 1) / 5))]
  );
  const sMin = Math.min(...sparkPts, 0);
  const sMax = Math.max(...sparkPts, 1);
  const sy = (v) => (SP_H - 6) - ((v - sMin) / (sMax - sMin || 1)) * (SP_H - 12);
  const sx = (i) => 10 + i * ((SP_W - 20) / 5);
  const sparkLineD = sparkPts.map((v, i) => `${i ? "L" : "M"}${sx(i).toFixed(1)},${sy(v).toFixed(1)}`).join(" ");
  const sparkDots = sparkPts.map((v, i) => `${sx(i).toFixed(1)},${sy(v).toFixed(1)}`);
  const yMaxLabel = Math.ceil(cMax / 25) * 25;
  const gridY = [0, 1, 2, 3].map((i) => PAD + i * ((BASE - PAD) / 3));
  const gridVals = [yMaxLabel, yMaxLabel - (yMaxLabel / 3), yMaxLabel - (2 * yMaxLabel / 3), cMin.toFixed(0)];

  return (
    <div className="dashboard-page">
      {/* Header */}
      <div className="dashboard-header">
        <div className="dashboard-header-left">
          <div className="dashboard-badge">
            <span>{t("dash.today")}</span>
          </div>
          <p className="dashboard-description">
            {t("dash.desc")}
          </p>
        </div>
        <button className="btn-primary dashboard-refresh-btn" onClick={loadData}>
          {t("dash.refresh")}
        </button>
      </div>

      {/* KPI Grid - 3 columns matching mockup */}
      <div className="kpi-grid-mockup">
        {/* Global Index Card */}
        <div className="kpi-card-mockup">
          <div className="kpi-label-mockup">{t("dash.global.index")}</div>
          <div className="kpi-value-row">
            <span className="kpi-value-mockup">{avgGpi}</span>
            <span className={`kpi-badge-green ${gpiChange < 0 ? "kpi-badge-red" : ""}`}>
              {gpiChange > 0 ? "+" : ""}{gpiChange}%
            </span>
          </div>
          <div className="kpi-sparkline">
            <svg width="100%" height="54" viewBox={`0 0 ${SP_W} ${SP_H}`} fill="none">
              <path
                d={sparkLineD}
                stroke="#4F46E5"
                strokeWidth="4"
                strokeLinecap="round"
                strokeLinejoin="round"
                fill="none"
              />
              {sparkDots.map((pt, i) => {
                const [cx, cy] = pt.split(",");
                return <circle key={i} cx={cx} cy={cy} r="5" fill="#4F46E5" stroke="#fff" strokeWidth="2" />;
              })}
            </svg>
          </div>
        </div>

        {/* At Risk Card */}
        <div className="kpi-card-mockup">
          <div className="kpi-label-mockup">{t("dash.at.risk")}</div>
          <div className="kpi-value-mockup kpi-value-red">{nAtRisk}</div>
          <div className="kpi-sublabel">{t("dash.ids.flagged")}</div>
        </div>

        {/* Accuracy Card */}
        <div className="kpi-card-mockup">
          <div className="kpi-label-mockup">{t("dash.accuracy")}</div>
          <div className="kpi-value-mockup">{accuracy}{accuracy !== "—" ? "%" : ""}</div>
          <div className="kpi-sublabel">{t("dash.model.score")}</div>
        </div>
        <div className="kpi-card-mockup"><div className="kpi-label-mockup">{t("dash.attendance")}</div><div className="kpi-value-mockup">{avgAttend}%</div><div className="kpi-sublabel">{t("dash.average")}</div></div>
      </div>

      {/* Chart + Risk distribution */}
      <div className="chart-grid-2">
        <div className="chart-panel">
          <div className="chart-header">
            <h2 className="chart-title">{t("dash.chart.title")}</h2>
            <span className="chart-period">{t("dash.chart.period")}</span>
          </div>
          <div className="chart-container">
            <svg width="100%" height="200" viewBox="0 0 558 200" preserveAspectRatio="xMidYMid meet">
              <defs>
                <linearGradient id="areaGradient" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#4F46E5" stopOpacity="0.25" />
                  <stop offset="100%" stopColor="#4F46E5" stopOpacity="0.02" />
                </linearGradient>
              </defs>
              {/* Grid lines */}
              {gridY.map((y, i) => (
                <line key={i} x1="30" y1={y} x2="538" y2={y} stroke="#E5E7EB" strokeWidth="1" />
              ))}
              {/* X-axis labels (matricule, numeric-only for legibility) */}
              {chartColabs.map((c, i) => (
                <text key={"xl" + i} x={px(i)} y="190" textAnchor="middle" fontSize="10" fontWeight="500" fill="#9CA3AF" fontFamily="Inter">
                  {shortId(c.USR_MATRICULE)}
                </text>
              ))}
              {/* Y-axis labels */}
              {gridY.map((y, i) => (
                <text key={"yl" + i} x="25" y={y + 4} textAnchor="end" fontSize="10" fontWeight="500" fill="#9CA3AF" fontFamily="Inter">
                  {Math.round(gridVals[i])}
                </text>
              ))}
              {/* Secondary line (predicted gpi_end) */}
              <path d={secondaryD} stroke="#A5B4FC" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" fill="none" />
              {/* Primary area fill */}
              <path d={areaD} fill="url(#areaGradient)" />
              {/* Primary line (current gpi) */}
              <path d={lineD} stroke="#4F46E5" strokeWidth="4" strokeLinecap="round" strokeLinejoin="round" fill="none" />
              {/* Data points - current */}
              {chartColabs.map((c, i) => (
                <circle key={"pc" + i} cx={px(i)} cy={scaleY(c.gpi_mean || 0)} r="5" fill="#4F46E5" stroke="#fff" strokeWidth="2.5" />
              ))}
              {/* Data points - predicted */}
              {chartColabs.map((c, i) => (
                <circle key={"sc" + i} cx={px(i)} cy={scaleY(c.gpi_end || c.gpi_mean || 0)} r="4" fill="#A5B4FC" stroke="#fff" strokeWidth="2" />
              ))}
            </svg>
            <div className="chart-legend">
              <span><i style={{ background: "#4F46E5" }} /> {t("dash.legend.current")}</span>
              <span><i style={{ background: "#A5B4FC" }} /> {t("dash.legend.predicted")}</span>
            </div>
          </div>
        </div>

        <div className="chart-panel shap-dashboard">
          <h2 className="chart-title">{t("dash.contribution")}</h2>
          <p className="chart-subtitle">{t("dash.contribution.sub")}</p>
          {riskData.length === 0 ? (
            <p style={{ color: "var(--ink-soft)", fontSize: 13 }}>{t("dash.no.factor")}</p>
          ) : (
            <>
              {riskData.map((d) => (
                <div className={`shap-dashboard-row ${d.avg_impact < 0 ? "red" : "green"}`} key={d.factor}>
                  <span>{factorLabel(d.factor)}</span>
                  <b>{d.avg_impact > 0 ? "+" : ""}{Number(d.avg_impact).toFixed(2)}</b>
                  <i />
                </div>
              ))}
              <p className="chart-hint">{t("dash.contribution.hint")}</p>
            </>
          )}
        </div>
      </div>

      {/* Employee IDs requiring attention */}
      <div className="panel">
        <div className="panel-head">{t("dash.attention")}</div>
        <div className="attention-grid">
          {attentionCases.map((c) => (
            <div key={c.USR_MATRICULE} className="attention-card" onClick={() => navigate(`/collaborateur/${c.USR_MATRICULE}`)}>
              <div className="attention-avatar">{formatId(c.USR_MATRICULE).slice(0, 2)}</div>
              <div className="attention-name">{employeeLabel(c)}</div>
              <div className="attention-profile">{c.profile_label}</div>
              <div className="attention-score-row">
                <span className="attention-score">{c.gpi_mean?.toFixed(0)}</span>
                <span className={`badge ${badgeClass(c.profile_label)}`}>{(c.risk_probability * 100).toFixed(0)}%</span>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Top 10 & Bottom 10 */}
      <div className="top-bottom-grid">
        <div className="panel">
          <div className="panel-head">{t("dash.top10")}</div>
          <table>
            <thead>
              <tr>
                <th>{t("dash.rank")}</th>
                <th>{t("dash.matricule")}</th>
                <th>{t("dash.score")}</th>
              </tr>
            </thead>
            <tbody>
              {top5.map((c, i) => (
                <tr key={c.USR_MATRICULE} onClick={() => navigate(`/collaborateur/${c.USR_MATRICULE}`)}>
                  <td style={{ fontWeight: 600, color: "var(--ink-soft)" }}>{i + 1}</td>
                  <td style={{ fontFamily: "monospace", fontWeight: 500 }}>{employeeLabel(c)}</td>
                  <td style={{ color: "var(--accent-progress)", fontWeight: 700 }}>{c.gpi_mean?.toFixed(0)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="panel">
          <div className="panel-head">{t("dash.bottom10")}</div>
          <table>
            <thead>
              <tr>
                <th>{t("dash.rank")}</th>
                <th>{t("dash.matricule")}</th>
                <th>{t("dash.score")}</th>
              </tr>
            </thead>
            <tbody>
              {bottom5.map((c, i) => (
                <tr key={c.USR_MATRICULE} onClick={() => navigate(`/collaborateur/${c.USR_MATRICULE}`)}>
                  <td style={{ fontWeight: 600, color: "var(--ink-soft)" }}>{i + 1}</td>
                  <td style={{ fontFamily: "monospace", fontWeight: 500 }}>{employeeLabel(c)}</td>
                  <td style={{ color: "var(--accent-risk)", fontWeight: 700 }}>{c.gpi_mean?.toFixed(0)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

export default Overview;
