import { useState, useEffect } from "react";
import { useTranslation } from "../i18n.jsx";

function Driver({ label, value, width, tone = "" }) {
  return (
    <div className="driver">
      <div className="driver-row"><span>{label}</span><span>{value}</span></div>
      <div className={`driver-bar ${tone}`}><i style={{ width }} /></div>
    </div>
  );
}

function RiskAnalysis() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
    const [actionMsg, setActionMsg] = useState("");
  const { t } = useTranslation();

  // Model feature names -> plain-language labels via translations;
  // unknown factors fall back to the raw name.
  const factorLabel = (factor) => {
    const key = `factor.${factor}`;
    const translated = t(key);
    return translated === key ? factor : translated;
  };

  useEffect(() => {
    fetch("http://localhost:8000/api/risk")
      .then((res) => res.json())
      .then(setData)
      .catch(() => setData(null))
      .finally(() => setLoading(false));
  }, []);

  const exportRiskReport = () => {
    if (!data) return;
    // Build a CSV from the live escalation queue + population
    const header = "Matricule,GPI Moyen,Tendance,Action recommandee\n";
    const rows = (data.escalation_queue || [])
      .map((e) => `${e.USR_MATRICULE},${e.gpi_mean},${e.trend_status},${e.action_recommandee || ""}`)
      .join("\n");
    const blob = new Blob(["\ufeff" + header + rows], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "risk_report.csv";
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
                setActionMsg(t("risk.export.done"));
  };

    if (loading) return <div className="loading">{t("common.loading")}</div>;
    if (!data) return <div className="loading">{t("risk.error")}</div>;

  const maxAbsImpact = Math.max(...data.top_drivers.map((d) => Math.abs(d.avg_impact)), 0.01);

  return (
    <div className="risk-page">
      <div className="page-header">
        <div>
                    <h1 className="page-title">{t("risk.analysis")}</h1>
          <p className="page-subtitle">{t("risk.subtitle")}</p>
        </div>
                <button className="btn-primary" onClick={exportRiskReport}>{t("risk.export")}</button>
      </div>

      {actionMsg && <p className="risk-action-msg">{actionMsg}</p>}

      <div className="risk-layout">
        <section className="card risk-card">
                    <h2 className="card-title">{t("risk.matrix")}</h2>
          <div className="risk-stat-grid">
            <div className="risk-stat low">
              <strong>{data.population.low}%</strong>
                                          <span>{t("risk.low.pop")}</span>
            </div>
            <div className="risk-stat medium">
              <strong>{data.population.medium}%</strong>
                            <span>{t("risk.medium.pop")}</span>
            </div>
            <div className="risk-stat high">
              <strong>{data.population.high}%</strong>
                            <span>{t("risk.high.pop")}</span>
            </div>
            <div className="risk-stat anomaly">
              <strong>{data.anomalies_count}</strong>
                            <span>{data.anomalies_count} {t("risk.anomalies")}</span>
            </div>
          </div>
          <div className="matrix">
                        <span className="matrix-label">{t("risk.monitor")}</span>
            <span className="matrix-label">{t("risk.coach")}</span>
            <span className="matrix-label">{t("risk.intervene")}</span>
            {data.matrix_points.slice(0, 40).map((p, i) => (
              <i
                key={i}
                className="matrix-dot"
                title={`${p.full_name ? `${p.USR_MATRICULE} - ${p.full_name}` : p.USR_MATRICULE} · ${p.risk_bucket}`}
                style={{
                  left: `${Math.min(95, Math.max(5, p.volatility * 100))}%`,
                  top: `${Math.min(95, Math.max(5, 50 - p.trend_slope * 3))}%`,
                }}
              />
            ))}
          </div>
        </section>

        <section className="card risk-card">
                    <h2 className="card-title">{t("risk.top.drivers")}</h2>
          {data.workload && (
            <div style={{ marginTop: 20 }}>
              <Driver
                                label={t("risk.workload")}
                value={`${data.workload.pct_high_workload}% ${t("risk.workload.pct")}`}
                width={`${Math.min(100, data.workload.pct_high_workload * 2)}%`}
                tone={data.workload.pct_high_workload > 20 ? "red" : ""}
              />
            </div>
          )}
          <div className="shap">
                        <h3>{t("risk.shap.title")}</h3>
            {data.top_drivers.map((d) => (
              <Driver
                key={d.factor}
                label={factorLabel(d.factor)}
                value={`${d.avg_impact > 0 ? "+" : ""}${Number(d.avg_impact).toFixed(2)}`}
                width={`${(Math.abs(d.avg_impact) / maxAbsImpact) * 100}%`}
                tone={d.avg_impact < 0 ? "red" : ""}
              />
            ))}
          </div>
        </section>
      </div>

      <div className="risk-bottom">
        <section className="card">
                    <h2 className="card-title">{t("risk.escalation")}</h2>
          {data.escalation_queue.map((e) => (
            <div key={e.USR_MATRICULE} className="queue-item red">
              <span>{e.full_name ? `${e.USR_MATRICULE} - ${e.full_name}` : e.USR_MATRICULE}</span>
              <b>{e.gpi_mean}</b>
            </div>
          ))}
                    {data.escalation_queue.length === 0 && <p>{t("risk.no.critical")}</p>}
        </section>

        <section className="card">
                    <h2 className="card-title">{t("risk.interventions")}</h2>
          {data.escalation_queue.map((e) => (
            <div key={e.USR_MATRICULE} className="intervention">
              {e.action_recommandee} — {e.full_name ? `${e.USR_MATRICULE} - ${e.full_name}` : e.USR_MATRICULE}
                            <small>{t("risk.triggered.by")} {e.trend_status.toLowerCase()}</small>
            </div>
          ))}
                    {data.escalation_queue.length === 0 && <p>{t("risk.no.intervention")}</p>}
        </section>
      </div>
    </div>
  );
}

export default RiskAnalysis;