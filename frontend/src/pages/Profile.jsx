import { useState, useEffect, useRef } from "react";
import axios from "axios";
import { useTranslation } from "../i18n.jsx";

const API_BASE = "http://localhost:8000";

const ACTIVITY = [
  { textKey: "profile.activity.hichem", metaKey: "profile.activity.today", badgeKey: "profile.activity.badge.high", tone: "high" },
  { textKey: "profile.activity.ines", metaKey: "profile.activity.yesterday", badgeKey: "profile.activity.badge.done", tone: "done" },
  { textKey: "profile.activity.thresholds", metaKey: "profile.activity.mon", badgeKey: "profile.activity.badge.done", tone: "done" },
];

function Profile() {
  const [info, setInfo] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const { t } = useTranslation();

  const fileInputRef = useRef(null);
  const [uploadingPhoto, setUploadingPhoto] = useState(false);
  const [photoMessage, setPhotoMessage] = useState("");

  const [showPasswordForm, setShowPasswordForm] = useState(false);
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [savingPassword, setSavingPassword] = useState(false);
  const [passwordMessage, setPasswordMessage] = useState("");
  const [passwordError, setPasswordError] = useState("");

  const loadProfile = () => {
    setLoading(true);
    axios.get(`${API_BASE}/api/profile`)
      .then((res) => {
        setInfo(res.data);
        setLoading(false);
      })
      .catch((err) => {
        console.error(err);
        setError(t("profile.load.error"));
        setLoading(false);
      });
  };

  useEffect(() => {
    loadProfile();
  }, []);

  const handlePhotoClick = () => {
    fileInputRef.current && fileInputRef.current.click();
  };

  const handlePhotoChange = (e) => {
    const file = e.target.files && e.target.files[0];
    if (!file) return;

    setUploadingPhoto(true);
    setPhotoMessage("");

    const formData = new FormData();
    formData.append("file", file);

    axios.put(`${API_BASE}/api/profile/photo`, formData, {
      headers: { "Content-Type": "multipart/form-data" },
    })
      .then((res) => {
        // cache-bust so the browser doesn't keep showing the old photo
        // when the new one lands at the same URL (same extension reused)
        const bustedUrl = `${res.data.photo_url}?t=${Date.now()}`;
        setInfo((prev) => ({ ...prev, photo_url: bustedUrl }));
        setPhotoMessage(t("profile.photo.updated"));
      })
      .catch((err) => {
        console.error(err);
        setPhotoMessage(t("profile.photo.error"));
      })
      .finally(() => {
        setUploadingPhoto(false);
        e.target.value = "";
      });
  };

  const handlePasswordSave = (e) => {
    e.preventDefault();
    setPasswordError("");
    setPasswordMessage("");

    if (newPassword !== confirmPassword) {
      setPasswordError(t("profile.password.mismatch"));
      return;
    }
    if (!newPassword) {
      setPasswordError(t("profile.password.empty"));
      return;
    }

    setSavingPassword(true);
    axios.put(`${API_BASE}/api/profile/password`, {
      current_password: currentPassword,
      new_password: newPassword,
    })
      .then(() => {
        setPasswordMessage(t("profile.password.updated"));
        setCurrentPassword("");
        setNewPassword("");
        setConfirmPassword("");
        setShowPasswordForm(false);
      })
      .catch((err) => {
        console.error(err);
        setPasswordError(
          err.response && err.response.status === 401
            ? t("profile.password.incorrect")
            : t("profile.password.error")
        );
      })
      .finally(() => setSavingPassword(false));
  };

  if (loading) return <div className="loading">{t("common.loading")}</div>;
  if (error) return <div className="loading" style={{ color: "#DC2626" }}>{error}</div>;

  // Neutral blank placeholder used when the manager has not uploaded a photo yet.
  const BLANK_AVATAR =
    "data:image/svg+xml;utf8," +
    encodeURIComponent(
      `<svg xmlns="http://www.w3.org/2000/svg" width="200" height="200" viewBox="0 0 200 200">` +
        `<rect width="200" height="200" rx="50%" fill="#EEF1F6"/>` +
        `<circle cx="100" cy="82" r="30" fill="#C7CED9"/>` +
        `<path d="M48 168c0-30 23-44 52-44s52 14 52 44" fill="#C7CED9"/>` +
        `</svg>`
    );

  const photoSrc = info.photo_url
    ? `${API_BASE}${info.photo_url}`
    : BLANK_AVATAR;

  return (
    <div className="profile-page">
      {/* Top header — no editable fields left here, so no save/cancel actions */}
      <div className="page-header profile-page-header">
        <div>
          <h1 className="page-title">{t("profile.page.title")}</h1>
          <p className="page-subtitle">{t("profile.page.subtitle")}</p>
        </div>
      </div>

      {/* Profile summary card */}
      <section className="profile-summary">
        <div className="profile-summary-body">
          <div className="profile-avatar-wrap">
            <img src={photoSrc} alt={info.full_name} />
            <span className="profile-status" title={t("profile.online")} />
          </div>

          <div className="profile-summary-meta">
            <h2 className="profile-name">{info.full_name}</h2>
            <p className="profile-role">{info.department}</p>
            <div className="profile-badges">
              <span className="profile-badge profile-badge-primary">{t("profile.admin")}</span>
              <span className="profile-badge profile-badge-success">&#10003; {t("profile.verified")}</span>
            </div>
          </div>

          <div className="profile-summary-cta">
            <input
              ref={fileInputRef}
              type="file"
              accept="image/png,image/jpeg,image/gif,image/webp"
              style={{ display: "none" }}
              onChange={handlePhotoChange}
            />
            <button
              type="button"
              className="btn-secondary"
              onClick={handlePhotoClick}
              disabled={uploadingPhoto}
            >
              {uploadingPhoto ? t("profile.photo.uploading") : t("profile.change.photo")}
            </button>
            {photoMessage && (
              <span style={{ display: "block", marginTop: 6, fontSize: 12, color: "var(--ink-soft)" }}>
                {photoMessage}
              </span>
            )}
          </div>
        </div>
      </section>

      {/* Content grid */}
      <div className="profile-grid">
        {/* Left column: read-only employee info + password */}
        <div className="profile-column">
          <section className="card profile-card-block">
            <div className="card-header">
              <h2 className="card-title">{t("profile.personal.info")}</h2>
            </div>
            {/* Read-only — sourced from the employee record (same as Employee IDs).
                Not editable here; contact your admin to update these fields. */}
            <div className="settings-form profile-form">
              <div className="profile-form-duo">
                <div className="form-group">
                  <label>{t("profile.full.name")}</label>
                  <input type="text" value={info.full_name} disabled readOnly />
                </div>
                <div className="form-group">
                  <label>{t("profile.matricule")}</label>
                  <input type="text" value={info.matricule} disabled readOnly />
                </div>
              </div>
              <div className="profile-form-duo">
                <div className="form-group">
                  <label>{t("profile.work.email")}</label>
                  <input type="text" value={info.email} disabled readOnly />
                </div>
                <div className="form-group">
                  <label>{t("profile.phone")}</label>
                  <input type="text" value={info.phone} disabled readOnly />
                </div>
              </div>
              <div className="form-group">
                <label>{t("profile.department")}</label>
                <input type="text" value={info.department} disabled readOnly />
              </div>
            </div>
          </section>

          <section className="card profile-card-block">
            <div className="card-header">
              <h2 className="card-title">{t("profile.password")}</h2>
            </div>
            <div className="settings-form profile-form">
              {!showPasswordForm ? (
                <button
                  type="button"
                  className="btn-secondary"
                  onClick={() => {
                    setShowPasswordForm(true);
                    setPasswordMessage("");
                    setPasswordError("");
                  }}
                >
                  {t("profile.change.password")}
                </button>
              ) : (
                <form onSubmit={handlePasswordSave}>
                  <div className="form-group">
                    <label htmlFor="current-password">{t("profile.current.password")}</label>
                    <input
                      id="current-password"
                      type="password"
                      value={currentPassword}
                      onChange={(e) => setCurrentPassword(e.target.value)}
                      autoComplete="current-password"
                    />
                  </div>
                  <div className="profile-form-duo">
                    <div className="form-group">
                      <label htmlFor="new-password">{t("profile.new.password")}</label>
                      <input
                        id="new-password"
                        type="password"
                        value={newPassword}
                        onChange={(e) => setNewPassword(e.target.value)}
                        autoComplete="new-password"
                      />
                    </div>
                    <div className="form-group">
                      <label htmlFor="confirm-password">{t("profile.confirm.password")}</label>
                      <input
                        id="confirm-password"
                        type="password"
                        value={confirmPassword}
                        onChange={(e) => setConfirmPassword(e.target.value)}
                        autoComplete="new-password"
                      />
                    </div>
                  </div>

                  {passwordError && (
                    <p style={{ color: "#DC2626", fontSize: 13, marginTop: 4 }}>{passwordError}</p>
                  )}
                  {passwordMessage && (
                    <p style={{ color: "var(--ink-soft)", fontSize: 13, marginTop: 4 }}>{passwordMessage}</p>
                  )}

                  <div style={{ display: "flex", gap: 8, marginTop: 8 }}>
                    <button
                      type="button"
                      className="btn-secondary"
                      onClick={() => {
                        setShowPasswordForm(false);
                        setCurrentPassword("");
                        setNewPassword("");
                        setConfirmPassword("");
                        setPasswordError("");
                      }}
                      disabled={savingPassword}
                    >
                      {t("profile.cancel")}
                    </button>
                    <button type="submit" className="btn-primary" disabled={savingPassword}>
                      {savingPassword ? t("profile.saving") : t("profile.save")}
                    </button>
                  </div>
                </form>
              )}
            </div>
          </section>
        </div>

        {/* Right column: activity */}
        <div className="profile-column">
          <section className="card profile-card-block">
            <div className="card-header">
              <h2 className="card-title">{t("profile.recent.activity")}</h2>
            </div>
            <div className="activity-list">
              {ACTIVITY.map((item) => (
                <div className="activity-item" key={item.textKey}>
                  <div>
                    <div className="activity-text">{t(item.textKey)}</div>
                    <div className="activity-meta">{t(item.metaKey)}</div>
                  </div>
                  <span className={`activity-badge ${item.tone}`}>{t(item.badgeKey)}</span>
                </div>
              ))}
            </div>
          </section>
        </div>
      </div>
    </div>
  );
}

export default Profile;
