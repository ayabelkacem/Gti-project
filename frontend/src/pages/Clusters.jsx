import { useEffect, useState } from "react";
import axios from "axios";
import { useTranslation } from "../i18n.jsx";

function Clusters() {
  const [clusters, setClusters] = useState([]);
  const [collaborateurs, setCollaborateurs] = useState([]);
  const [loading, setLoading] = useState(true);
  const { t } = useTranslation();

  useEffect(() => {
    Promise.all([
      axios.get("http://localhost:8000/api/clusters"),
      axios.get("http://localhost:8000/api/clusters/details")
    ]).then(([clustersRes, collabRes]) => {
      setClusters(clustersRes.data);
      setCollaborateurs(collabRes.data);
      setLoading(false);
    }).catch(err => {
      console.error(err);
      setLoading(false);
    });
  }, []);

  const badgeClass = (profile) => {
    if (profile === "? Risque") return "risque";
    if (profile === "Stables en D?clin") return "declin";
    if (profile === "Instables ? Potentiel") return "potentiel";
    return "stable";
  };

  if (loading) return <div className="loading">{t("common.loading")}</div>;

  const width = 700, height = 400, padding = 50;
  const xMax = 100, yMax = 1.3;

  const colorMap = {
    "Performants Stables": "#2F6E5E",
    "Instables ? Potentiel": "#4B6485",
    "Stables en D?clin": "#C08A2E",
    "? Risque": "#B5482A",
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">{t("clusters.title")}</h1>
          <p className="page-subtitle">{t("clusters.subtitle", { n: collaborateurs.length })}</p>
        </div>
      </div>

      <div className="panel">
        <div className="panel-head">{t("clusters.summary")}</div>
        <table>
          <thead>
            <tr>
              <th>{t("clusters.table.profile")}</th>
              <th>{t("clusters.table.count")}</th>
              <th>{t("clusters.table.gpi")}</th>
              <th>{t("clusters.table.volatility")}</th>
              <th>{t("clusters.table.trend")}</th>
            </tr>
          </thead>
          <tbody>
            {clusters.map((c, i) => (
              <tr key={i}>
                <td><span className={`badge ${badgeClass(c.profile_label)}`}>{c.profile_label}</span></td>
                <td style={{fontWeight: 600}}>{c.n}</td>
                <td style={{fontWeight: 600}}>{c.gpi_moyen}</td>
                <td style={{fontWeight: 500}}>{c.volatilite}</td>
                <td style={{fontWeight: 600, color: c.tendance > 0 ? "var(--accent-progress)" : "var(--accent-risk)"}}>
                  {c.tendance > 0 ? "+" : ""}{c.tendance}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="card">
        <h3 className="card-title">{t("clusters.scatter.title")}</h3>
        <p className="card-subtitle" style={{ marginBottom: "16px", color: "var(--ink-soft)", fontSize: "14px" }}>
          {t("clusters.scatter.subtitle")}
        </p>

        <svg width={width} height={height} style={{ overflow: "visible" }}>
          <line x1={padding} y1={height - padding} x2={width - 20} y2={height - padding} stroke="#E5E7EB" strokeWidth="1" />
          <line x1={padding} y1={padding} x2={padding} y2={height - padding} stroke="#E5E7EB" strokeWidth="1" />

          <text x={width / 2} y={height - 10} textAnchor="middle" fontSize="12" fill="#6B7280" fontWeight="500">{t("clusters.axis.gpi")}</text>
          <text x={15} y={height / 2} textAnchor="middle" fontSize="12" fill="#6B7280" fontWeight="500" transform={`rotate(-90, 15, ${height / 2})`}>{t("clusters.axis.variation")}</text>

          {collaborateurs.map((c) => {
            const x = padding + (c.gpi_mean / xMax) * (width - padding - 20);
            const y = (height - padding) - ((c.coef_variation || 0) / yMax) * (height - padding - 20);
            return (
              <circle
                key={c.USR_MATRICULE}
                cx={x}
                cy={y}
                r="6"
                fill={colorMap[c.profile_label] || "#999"}
                opacity="0.75"
                style={{ transition: "all 0.2s ease", cursor: "pointer" }}
                onMouseEnter={(e) => {
                  e.target.setAttribute("r", "8");
                  e.target.setAttribute("opacity", "1");
                }}
                onMouseLeave={(e) => {
                  e.target.setAttribute("r", "6");
                  e.target.setAttribute("opacity", "0.75");
                }}
              >
                <title>{c.USR_MATRICULE} ? {c.profile_label}</title>
              </circle>
            );
          })}
        </svg>

        <div className="cluster-legend">
          {Object.entries(colorMap).map(([label, color]) => (
            <div key={label} className="legend-item">
              <div className="legend-dot" style={{ background: color }}></div>
              {label}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

export default Clusters;
