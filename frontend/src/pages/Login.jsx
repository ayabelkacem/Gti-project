import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useTranslation } from "../i18n.jsx";
import "../styles/Login.css";

function Login({ onLogin }) {
  const navigate = useNavigate();
  const { t } = useTranslation();
  const [matricule, setMatricule] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleLogin = async (e) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const res = await fetch("http://localhost:8000/api/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ matricule, password }),
      });

      const data = await res.json().catch(() => null);

      if (!res.ok) {
        // fetch doesn't throw on 4xx — this has to be checked explicitly, or
        // a failed login silently continues to the dashboard.
        setError((data && data.detail) || t("login.error"));
        setLoading(false);
        return;
      }

      onLogin(data.manager);
      setLoading(false);
      navigate("/dashboard");
    } catch (err) {
      setLoading(false);
      setError(t("login.error"));
    }
  };

  return (
    <div className="login-page">
      {/* Left brand panel */}
      <div className="login-brand">
        <div className="brand-login-header">
          <div className="brand-logo">
            <img src="/logo.png" alt="Logo" width="40" height="40" style={{borderRadius: 12}} />
          </div>
          <div>
            <div className="brand-title">{t("login.brand.title")}</div>
            <div className="brand-sub">{t("app.sub")}</div>
          </div>
        </div>

        <div className="brand-badge">{t("login.brand.badge")}</div>

        <h2 className="brand-headline">{t("login.headline")}</h2>

        <p className="brand-desc">
          {t("login.desc")}
        </p>

        <div className="brand-features">
          <div className="brand-feature-card">
            <div className="feature-icon">◈</div>
            <div className="feature-text">
              <strong>{t("login.pred.quality")}</strong>
              <span>94.2% AUC</span>
            </div>
          </div>
          <div className="brand-feature-card">
            <div className="feature-icon green">◉</div>
            <div className="feature-text">
              <strong>{t("login.cohorts")}</strong>
              <span>18 {t("login.cohorts").toLowerCase()}</span>
            </div>
          </div>
          <div className="brand-feature-card">
            <div className="feature-icon amber">▲</div>
            <div className="feature-text">
              <strong>{t("login.anomalies")}</strong>
              <span>7 {t("login.anomalies").toLowerCase()}</span>
            </div>
          </div>
        </div>

        <div className="brand-footer">{t("login.verify.copy")}</div>
      </div>

      {/* Right glassmorphic panel */}
      <div className="login-panel">
        <div className="login-card">
          <div className="login-card-top">
            <div className="login-tabs">
              <button type="button" className="login-tab active">{t("login.tab.signin")}</button>
            </div>

            <p className="login-card-sub">{t("login.card.sub")}</p>

            <form onSubmit={handleLogin}>
              <div className="login-input-group">
                <input
                  type="text"
                  value={matricule}
                  onChange={(e) => setMatricule(e.target.value)}
                  placeholder={t("login.matricule.placeholder")}
                  required
                />
              </div>

              <div className="login-input-group">
                <input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder={t("login.password.placeholder")}
                  required
                />
              </div>

              <div className="login-input-group">
                <input
                  type="text"
                  value=""
                  placeholder={t("login.workspace.placeholder")}
                  readOnly
                />
              </div>

              <div className="login-options">
                <label className="remember-me">
                  <input type="checkbox" defaultChecked />
                  <span>{t("login.remember")}</span>
                </label>
                <a href="#" className="forgot-link">{t("login.forgot")}</a>
              </div>

              {error && <div className="error-message">{error}</div>}

              <button type="submit" disabled={loading} className="login-submit">
                {loading ? t("login.signing") : t("login.signin")}
              </button>
            </form>
          </div>

          <div className="login-card-bottom">
            <div className="verify-row">
              <span className="verify-dot" />
              <span>{t("login.verified")}</span>
            </div>
            <p className="verify-copy">{t("login.verify.copy")}</p>
          </div>
        </div>
      </div>
    </div>
  );
}

export default Login;
