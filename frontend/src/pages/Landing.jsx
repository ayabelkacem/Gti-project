import { NavLink } from "react-router-dom";
import { useTranslation, LanguageToggle } from "../i18n.jsx";
import "./Landing.css";

export default function Landing() {
  const { t } = useTranslation();
  return (
    <div className="landing-page">
      {/* Header */}
      <header className="landing-header">
        <div className="header-content">
          <div className="logo">
            <div className="logo-image">
              <img src="/logo.png" alt="Logo" width="47" height="42" style={{borderRadius: 10}} />
            </div>
            <div className="brand-text">
              <div className="brand-title">{t("landing.brand.title")}</div>
              <div className="brand-sub">{t("app.sub")}</div>
            </div>
          </div>

          <div className="header-right">
            <LanguageToggle />
            <NavLink to="/login" className="login-btn">{t("landing.login")}</NavLink>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="landing-main">
        <div className="main-grid">
          {/* Left Column */}
                    <div className="left-column">
            <div className="badge-pill">{t("landing.badge")}</div>

            <h1 className="main-heading">
              {t("landing.heading")}
            </h1>

            <p className="main-description">
              {t("landing.description")}
            </p>
          </div>

          {/* Right Column - White Card */}
          <div className="right-column">
            <div className="perf-card">
              {/* Real KPIs computed from the ML outputs (refresh when the pipeline is re-run):
                  score = avg GPI over the analyzed collaborators (axe3_clusters.csv)
                  badge = forecast trend of the avg GPI (axe1_final_predictions.csv)
                  risk = collaborators marked at risk (axe3_clusters.csv)
                  accuracy = risk model CV accuracy (axe2_final_summary.json)
                  anomaly = z-score + isolation-forest anomalies (axe3_anomalies*.csv) */}
              {/* Performance Header Row */}
              <div className="perf-header">
                                <span className="perf-label">{t("landing.perf.label")}</span>
                <span className="perf-badge negative">-1.1%</span>
              </div>

              {/* Big Number */}
              <div className="perf-score">55.9</div>

              {/* Chart */}
              <div className="perf-chart">
                <svg viewBox="0 0 480 130" className="chart-svg" preserveAspectRatio="none">
                  <defs>
                    <linearGradient id="chartGradient" x1="0%" y1="0%" x2="0%" y2="100%">
                      <stop offset="0%" stopColor="#4F46E5" stopOpacity="0.15"/>
                      <stop offset="100%" stopColor="#4F46E5" stopOpacity="0"/>
                    </linearGradient>
                  </defs>
                  {/* Grid lines */}
                  <line x1="0" y1="25" x2="480" y2="25" stroke="#E5E7EB" strokeWidth="1"/>
                  <line x1="0" y1="55" x2="480" y2="55" stroke="#E5E7EB" strokeWidth="1"/>
                  <line x1="0" y1="85" x2="480" y2="85" stroke="#E5E7EB" strokeWidth="1"/>
                  <line x1="0" y1="115" x2="480" y2="115" stroke="#E5E7EB" strokeWidth="1"/>
                  {/* Area fill */}
                  <path d="M 0 100 C 40 95, 60 88, 90 82 C 130 74, 160 78, 200 65 C 240 52, 270 55, 310 45 C 350 35, 380 40, 420 28 C 440 23, 460 18, 480 12 L 480 130 L 0 130 Z"
                        fill="url(#chartGradient)"/>
                  {/* Line */}
                  <path d="M 0 100 C 40 95, 60 88, 90 82 C 130 74, 160 78, 200 65 C 240 52, 270 55, 310 45 C 350 35, 380 40, 420 28 C 440 23, 460 18, 480 12"
                        fill="none" stroke="#4F46E5" strokeWidth="3" strokeLinecap="round"/>
                  {/* Secondary dashed line */}
                  <path d="M 0 110 C 60 104, 120 98, 200 90 C 280 82, 360 76, 480 68"
                        fill="none" stroke="#7C3AED" strokeWidth="2" strokeDasharray="6 6" opacity="0.45"/>
                  {/* Data points */}
                  <circle cx="90" cy="82" r="4" fill="#fff" stroke="#4F46E5" strokeWidth="2.5"/>
                  <circle cx="200" cy="65" r="4" fill="#fff" stroke="#4F46E5" strokeWidth="2.5"/>
                  <circle cx="310" cy="45" r="4" fill="#fff" stroke="#4F46E5" strokeWidth="2.5"/>
                  <circle cx="420" cy="28" r="4" fill="#fff" stroke="#4F46E5" strokeWidth="2.5"/>
                  <circle cx="480" cy="12" r="5" fill="#4F46E5" stroke="#fff" strokeWidth="2.5"/>
                </svg>
              </div>

              {/* Divider */}
              <div className="perf-divider"></div>

              {/* Stats Grid */}
              <div className="perf-stats">
                <div className="perf-stat">
                                    <div className="stat-label">{t("landing.stats.risk")}</div>
                  <div className="stat-value red">14</div>
                </div>
                <div className="perf-stat">
                                    <div className="stat-label">{t("landing.stats.accuracy")}</div>
                  <div className="stat-value">93.3%</div>
                </div>
                <div className="perf-stat">
                                    <div className="stat-label">{t("landing.stats.anomaly")}</div>
                  <div className="stat-value orange">13</div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </main>

      {/* Four analysis axes */}
      <section className="axes-section">
        <div className="axes-inner">
          <div className="axes-head">
            <h2 className="axes-title">{t("landing.axes.title")}</h2>
            <p className="axes-subtitle">{t("landing.axes.subtitle")}</p>
          </div>

          <div className="axes-grid">
            <div className="axe-card">
              <span className="axe-num">01</span>
              <h3 className="axe-card-title">{t("landing.axes.a1.title")}</h3>
              <p className="axe-card-desc">{t("landing.axes.a1.desc")}</p>
            </div>
            <div className="axe-card">
              <span className="axe-num">02</span>
              <h3 className="axe-card-title">{t("landing.axes.a2.title")}</h3>
              <p className="axe-card-desc">{t("landing.axes.a2.desc")}</p>
            </div>
            <div className="axe-card">
              <span className="axe-num">03</span>
              <h3 className="axe-card-title">{t("landing.axes.a3.title")}</h3>
              <p className="axe-card-desc">{t("landing.axes.a3.desc")}</p>
            </div>
            <div className="axe-card">
              <span className="axe-num">04</span>
              <h3 className="axe-card-title">{t("landing.axes.a4.title")}</h3>
              <p className="axe-card-desc">{t("landing.axes.a4.desc")}</p>
            </div>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="landing-footer">
        <div className="footer-grid">
          <div className="footer-column">
            <h3 className="footer-title">{t("landing.brand.title")}</h3>
            <p className="footer-text">{t("app.sub")}</p>
          </div>
        </div>
      </footer>
    </div>
  );
}