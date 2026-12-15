import { useEffect, useState } from "react";
import axios from "axios";
import { useTranslation } from "../i18n.jsx";

function Anomalies() {
  const [data, setData] = useState({ zscore: [], isolation_forest: [] });
  const [loading, setLoading] = useState(true);
  const { t } = useTranslation();

  useEffect(() => {
    axios.get("http://localhost:8000/api/anomalies")
      .then(res => {
        setData(res.data);
        setLoading(false);
      })
      .catch(err => {
        console.error(err);
        setLoading(false);
      });
  }, []);

  if (loading) return <div className="loading">{t("common.loading")}</div>;

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">{t("anomalies.title")}</h1>
          <p className="page-subtitle">{t("anomalies.subtitle")}</p>
        </div>
      </div>

      <div className="panel">
        <div className="panel-head">{t("anomalies.zscore")} ({data.zscore.length} {t("anomalies.cases")})</div>
        {data.zscore.length > 0 ? (
          <table>
            <thead>
              <tr>
                <th>{t("anomalies.table.matricule")}</th>
                <th>{t("anomalies.table.period")}</th>
                <th>{t("anomalies.table.indicator")}</th>
                <th>{t("anomalies.table.value")}</th>
                <th>{t("anomalies.table.mean")}</th>
                <th>{t("anomalies.table.gap")}</th>
                <th>{t("anomalies.table.action")}</th>
              </tr>
            </thead>
            <tbody>
              {data.zscore.map((a, i) => (
                <tr key={i}>
                  <td className="id-cell" style={{fontWeight: 600, fontFamily: "monospace"}}>{a.USR_MATRICULE}</td>
                  <td style={{fontWeight: 500}}>{a.MOIS}/{a.ANNEE}</td>
                  <td><span className="badge stable">{a.indicator}</span></td>
                  <td style={{fontWeight: 600}}>{a.value.toFixed(1)}</td>
                  <td style={{fontWeight: 500, color: "var(--ink-soft)"}}>{a.collaborator_mean.toFixed(1)}</td>
                  <td style={{fontWeight: 700, color: a.direction === "baisse" ? "var(--accent-risk)" : "var(--accent-warn)", letterSpacing: "-0.2px"}}>
                    {a.pct_change > 0 ? "+" : ""}{a.pct_change.toFixed(1)}%
                  </td>
                  <td style={{ fontSize: "13px", color: "var(--ink-soft)", fontWeight: 500 }}>{a.action_recommandee}</td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <p style={{ padding: "24px", color: "var(--ink-faint)", textAlign: "center" }}>{t("anomalies.empty")}</p>
        )}
      </div>

      <div className="panel">
        <div className="panel-head">{t("anomalies.forest")} ({data.isolation_forest.length} {t("anomalies.cases")})</div>
        {data.isolation_forest.length > 0 ? (
          <table>
            <thead>
              <tr>
                <th>{t("anomalies.table.matricule")}</th>
                <th>{t("anomalies.table.period")}</th>
                <th>{t("anomalies.table.qual")}</th>
                <th>{t("anomalies.table.depass")}</th>
                <th>{t("anomalies.table.isolation")}</th>
                <th>{t("anomalies.table.action")}</th>
              </tr>
            </thead>
            <tbody>
              {data.isolation_forest.map((a, i) => (
                <tr key={i}>
                  <td className="id-cell" style={{fontWeight: 600, fontFamily: "monospace"}}>{a.USR_MATRICULE}</td>
                  <td style={{fontWeight: 500}}>{a.MOIS}/{a.ANNEE}</td>
                  <td style={{fontWeight: 600}}>{a.QUAL.toFixed(1)}</td>
                  <td style={{fontWeight: 600}}>{a.DEPASS.toFixed(1)}</td>
                  <td style={{fontWeight: 600, color: "var(--primary)"}}>{a.isolation_score.toFixed(4)}</td>
                  <td style={{ fontSize: "13px", color: "var(--ink-soft)", fontWeight: 500 }}>{a.action_recommandee}</td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <p style={{ padding: "24px", color: "var(--ink-faint)", textAlign: "center" }}>{t("anomalies.empty")}</p>
        )}
      </div>
    </div>
  );
}

export default Anomalies;
