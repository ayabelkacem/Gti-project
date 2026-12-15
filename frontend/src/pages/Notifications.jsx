import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import axios from "axios";
import { useTranslation } from "../i18n.jsx";

const TAG_CLASS = {
  Urgent: "urgent-tag",
  Warning: "warning-tag",
  Action: "action-tag",
  Suggestion: "suggestion-tag",
  Passed: "passed-tag",
  Info: "passed-tag",
};

const FILTERS = [
  { key: "all" },
  { key: "risk" },
  { key: "coaching" },
];

function Notifications() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [filter, setFilter] = useState("all");
  const navigate = useNavigate();
  const { t } = useTranslation();

  useEffect(() => {
    axios
      .get("http://localhost:8000/api/notifications")
      .then((res) => {
        setData(res.data);
        setLoading(false);
      })
      .catch((err) => {
        console.error(err);
                setError(t("notifications.error"));
        setLoading(false);
      });
  }, []);

    if (loading) return <div className="loading">{t("common.loading")}</div>;
  if (error) return <div className="loading" style={{ color: "#DC2626" }}>{error}</div>;

  const notifications = data.notifications || [];
  const visible = filter === "all" ? notifications : notifications.filter((n) => n.category === filter);

  return (
    <div className="notifications-page">
      {/* Page Header */}
      <div className="notifications-header">
        <div className="notifications-header-left">
                    <h1 className="page-title">{t("notifications")}</h1>
          <p className="page-subtitle">{t("notifications.subtitle")}</p>
        </div>
        <div className="notifications-header-right">
                    <span className="notification-badge unread-badge">{data.unread_count} {t("notifications.unread")}</span>
          <span className="notification-badge urgent-badge">{data.urgent_count} {t("notifications.urgent")}</span>
        </div>
      </div>

      <div className="notifications-layout">
        {/* Left Column - Notifications List */}
        <div className="notifications-main">
          {/* Filter Tabs */}
          <div className="notification-filters">
            {FILTERS.map((f) => (
              <button
                key={f.key}
                className={`filter-btn${filter === f.key ? " active" : ""}`}
                onClick={() => setFilter(f.key)}
              >
                                {t("notifications.filter." + f.key)}
              </button>
            ))}
          </div>

          {/* Notifications List */}
          <div className="notifications-list">
            {visible.length === 0 && (
              <p style={{ padding: "24px", color: "var(--ink-faint)", textAlign: "center" }}>
                                {t("notifications.empty")}
              </p>
            )}

            {visible.map((n) => (
              <div
                key={n.id}
                className={`notification-item${n.tag === "Urgent" ? " urgent unread" : ""}`}
              >
                <div className="notification-content-wrapper">
                  <div className="notification-header">
                    <h3 className="notification-title">{n.title}</h3>
                    <span className={`notification-tag ${TAG_CLASS[n.tag] || "action-tag"}`}>{n.tag}</span>
                  </div>
                  <p className="notification-desc">{n.desc}</p>
                  <div className="notification-footer">
                    <span className="notification-time">{n.meta}</span>
                    <button
                      className={`notification-action-btn${n.tag === "Urgent" ? "" : " secondary"}`}
                      onClick={() => navigate(`/collaborateur/${n.USR_MATRICULE}`)}
                    >
                      {n.action_label}
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Right Column - Summary Cards */}
        <div className="notifications-sidebar">
          {/* Notification Summary */}
          <div className="sidebar-card">
                        <h3 className="sidebar-card-title">{t("notifications.summary.title")}</h3>
            <div className="summary-list">
              <div className="summary-item">
                                <span className="summary-label">{t("notifications.summary.risk")}</span>
                <span className="summary-value risk-value">{data.summary.risk_alerts}</span>
              </div>
              <div className="summary-item">
                                <span className="summary-label">{t("notifications.summary.coaching")}</span>
                <span className="summary-value coaching-value">{data.summary.coaching_plans}</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default Notifications;
