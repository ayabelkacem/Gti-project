import { useState, useEffect, useRef } from "react";
import { BrowserRouter, Routes, Route, NavLink, useNavigate } from "react-router-dom";
import axios from "axios";
import Login from "./pages/Login";
import Landing from "./pages/Landing";
import Overview from "./pages/Overview";
import CollaboratorDetail from "./pages/CollaboratorDetail";
import Clusters from "./pages/Clusters";
import Anomalies from "./pages/Anomalies";
import ClientIdsPage from "./pages/ClientIdsPage";
import RiskAnalysis from "./pages/RiskAnalysis";
import Profile from "./pages/Profile";
import Notifications from "./pages/Notifications";
import "./App.css";
import { useTranslation } from "./i18n.jsx";

function initialsFromName(name) {
  if (!name || name === "—") return "?";
  const parts = name.trim().split(/\s+/);
  return parts.slice(0, 2).map((p) => p[0]?.toUpperCase() || "").join("");
}

function Sidebar({ onLogout, manager }) {
  const navigate = useNavigate();
  const { t } = useTranslation();

  const handleLogoutClick = () => {
    if (onLogout) onLogout();
    navigate("/login");
  };

  const displayName = manager?.full_name || t("presence.name");
  const displayRole = manager?.department || t("presence.role");

  return (
    <aside className="sidebar">
      <div className="logo-lockup">
        <div className="logo-icon">
          <img src="/logo.png" alt="Logo" width="40" height="40" style={{borderRadius: 10}} />
        </div>
                <div className="logo-text">
          <div className="logo-title">{t("app.title")}</div>
          <div className="logo-sub">{t("app.sub")}</div>
        </div>
      </div>

      <nav className="nav">
                <NavLink to="/dashboard" className={({isActive}) => isActive ? "active" : ""}>◈ {t("dashboard")}</NavLink>
        <NavLink to="/collaborateurs" className={({isActive}) => isActive ? "active" : ""}>◎ {t("employee.ids")}</NavLink>
        <NavLink to="/risk-analysis" className={({isActive}) => isActive ? "active" : ""}>△ {t("risk.analysis")}</NavLink>
        <NavLink to="/notifications" className={({isActive}) => isActive ? "active" : ""}>◻ {t("notifications")}</NavLink>
        <NavLink to="/profile" className={({isActive}) => isActive ? "active" : ""}>☺ {t("profile")}</NavLink>
      </nav>

      <div className="sidebar-bottom">
        <div className="presence-card">
          <div className="presence-avatar">{initialsFromName(manager?.full_name)}</div>
          <div className="presence-meta">
                      <div className="presence-name">{displayName}</div>
            <div className="presence-role">{displayRole}</div>
          </div>
        </div>
                <button className="logout-link" onClick={handleLogoutClick}>{t("logout")}</button>
      </div>
    </aside>
  );
}

function TopBar({ manager }) {
  // Real unread count from /api/notifications, replacing the old
  // hardcoded "3". Refetched on mount; see note in App() below about
  // why this doesn't live-update across route changes yet.
  const [unreadCount, setUnreadCount] = useState(null);
  const { t } = useTranslation();
  const navigate = useNavigate();

  // ---- Global topbar search (profiles + pages/paramètres) ----
  const [query, setQuery] = useState("");
  const [searchOpen, setSearchOpen] = useState(false);
  const [employees, setEmployees] = useState(null); // lazily loaded once
  const searchRef = useRef(null);

  // Fetch employees only when the user first interacts with the search.
  useEffect(() => {
    if (!searchOpen || employees) return;
    axios.get("http://localhost:8000/api/collaborateurs/enriched")
      .then(res => setEmployees(res.data))
      .catch(() => setEmployees([]));
  }, [searchOpen, employees]);

  // Close the results dropdown on outside click.
  useEffect(() => {
    const onClickOutside = (e) => {
      if (searchRef.current && !searchRef.current.contains(e.target)) setSearchOpen(false);
    };
    document.addEventListener("mousedown", onClickOutside);
    return () => document.removeEventListener("mousedown", onClickOutside);
  }, []);

  // Navigable pages ("paramètres" side of the search).
  const searchablePages = [
    { path: "/dashboard", label: t("dashboard"), keywords: "dashboard tableau bord accueil home" },
    { path: "/collaborateurs", label: t("employee.ids"), keywords: "annuaire employés employes ids directory" },
    { path: "/risk-analysis", label: t("risk.analysis"), keywords: "risque risk analyse analysis" },
    { path: "/notifications", label: t("notifications"), keywords: "notifications alertes" },
    { path: "/profile", label: t("profile"), keywords: "profil profile paramètres parametres settings compte" },
  ];

  const q = query.trim().toLowerCase();
  const employeeResults = q && Array.isArray(employees)
    ? employees.filter(c =>
        String(c.USR_MATRICULE).includes(q) ||
        (c.full_name || "").toLowerCase().includes(q) ||
        (c.department || "").toLowerCase().includes(q)
      ).slice(0, 6)
    : [];
  const pageResults = q
    ? searchablePages.filter(p =>
        p.label.toLowerCase().includes(q) || p.keywords.includes(q)
      ).slice(0, 4)
    : [];
  const hasResults = employeeResults.length > 0 || pageResults.length > 0;

  const goTo = (path) => {
    navigate(path);
    setSearchOpen(false);
    setQuery("");
  };

  useEffect(() => {
    let cancelled = false;
    axios.get("http://localhost:8000/api/notifications")
      .then(res => {
        if (!cancelled) setUnreadCount(res.data.unread_count);
      })
      .catch(() => {
        if (!cancelled) setUnreadCount(null);
      });
    return () => { cancelled = true; };
  }, []);

  return (
    <header className="topbar">
      <div className="search-wrap" ref={searchRef}>
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#9CA3AF" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
          <circle cx="11" cy="11" r="8"/>
          <line x1="21" y1="21" x2="16.65" y2="16.65"/>
        </svg>
        <input
          className="search"
          placeholder={t("search.placeholder")}
          autoComplete="off"
          autoCorrect="off"
          spellCheck={false}
          value={query}
          onChange={(e) => { setQuery(e.target.value); setSearchOpen(true); }}
          onFocus={() => setSearchOpen(true)}
          onKeyDown={(e) => {
            if (e.key === "Enter") {
              const first = employeeResults[0];
              if (first) goTo(`/collaborateur/${first.USR_MATRICULE}`);
              else if (pageResults[0]) goTo(pageResults[0].path);
            } else if (e.key === "Escape") {
              setSearchOpen(false);
            }
          }}
        />
        {/* Only render the panel when it actually has results — avoids
            any empty/blank box appearing while typing. */}
        {searchOpen && q && hasResults && (
          <div className="search-results">
            {employeeResults.length > 0 && (
              <>
                <div className="search-section">{t("search.section.profiles")}</div>
                {employeeResults.map(c => (
                  <button key={c.USR_MATRICULE} type="button" className="search-item"
                    onClick={() => goTo(`/collaborateur/${c.USR_MATRICULE}`)}>
                    <span className="search-item-title">{c.full_name}</span>
                    <span className="search-item-sub">{c.USR_MATRICULE}{c.department ? ` · ${c.department}` : ""}</span>
                  </button>
                ))}
              </>
            )}
            {pageResults.length > 0 && (
              <>
                <div className="search-section">{t("search.section.pages")}</div>
                {pageResults.map(p => (
                  <button key={p.path} type="button" className="search-item"
                    onClick={() => goTo(p.path)}>
                    <span className="search-item-title">{p.label}</span>
                  </button>
                ))}
              </>
            )}
          </div>
        )}
      </div>
      <div className="top-actions">
        <NavLink to="/notifications" className="notification-bell">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#4F46E5" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9" />
            <path d="M13.73 21a2 2 0 0 1-3.46 0" />
          </svg>
          {unreadCount !== null && unreadCount > 0 && (
            <span className="notification-badge">{unreadCount}</span>
          )}
        </NavLink>
                <NavLink to="/profile" className="profile-link">{initialsFromName(manager?.full_name)}</NavLink>
      </div>
    </header>
  );
}

function App() {
  const [loggedIn, setLoggedIn] = useState(false);
  // Real logged-in manager's identity (matricule/full_name/department, as
  // returned by /api/auth/me from the session set at login). Replaces the
  // hardcoded "Ines Manager" / "IM" that used to show regardless of who
  // actually logged in.
  const [manager, setManager] = useState(null);

  useEffect(() => {
    if (!loggedIn) {
      setManager(null);
      return;
    }
    let cancelled = false;
    axios.get("http://localhost:8000/api/auth/me")
      .then((res) => {
        if (!cancelled) setManager(res.data);
      })
      .catch(() => {
        if (!cancelled) setManager(null);
      });
    return () => { cancelled = true; };
  }, [loggedIn]);

  const handleLogout = async () => {
    try {
      // Clear the backend session
      await fetch("http://localhost:8000/api/auth/logout", { method: "POST" });
    } catch (err) {
      console.error("Logout failed:", err);
    }
    // Reset the frontend session regardless of backend response
    setLoggedIn(false);
  };

  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<Login onLogin={() => setLoggedIn(true)} />} />
        <Route path="/" element={<Landing />} />
        
        {loggedIn && (
          <Route path="/dashboard" element={
            <div className="app">
              <Sidebar onLogout={handleLogout} manager={manager} />
              <div className="main-column">
                <TopBar manager={manager} />
                <main>
                  <Overview />
                </main>
              </div>
            </div>
          } />
        )}
        
        {loggedIn && (
          <Route path="/collaborateur" element={
            <div className="app">
              <Sidebar onLogout={handleLogout} manager={manager} />
              <div className="main-column">
                <TopBar manager={manager} />
                <main>
                  <CollaboratorDetail />
                </main>
              </div>
            </div>
          } />
        )}
        
        {loggedIn && (
          <Route path="/collaborateur/:matricule" element={
            <div className="app">
              <Sidebar onLogout={handleLogout} manager={manager} />
              <div className="main-column">
                <TopBar manager={manager} />
                <main>
                  <CollaboratorDetail />
                </main>
              </div>
            </div>
          } />
        )}
        
        {loggedIn && (
          <Route path="/collaborateurs" element={
            <div className="app">
              <Sidebar onLogout={handleLogout} manager={manager} />
              <div className="main-column">
                <TopBar manager={manager} />
                <main>
                  <ClientIdsPage />
                </main>
              </div>
            </div>
          } />
        )}
        
        {loggedIn && (
          <Route path="/clusters" element={
            <div className="app">
              <Sidebar onLogout={handleLogout} manager={manager} />
              <div className="main-column">
                <TopBar manager={manager} />
                <main>
                  <Clusters />
                </main>
              </div>
            </div>
          } />
        )}
        
        {loggedIn && (
          <Route path="/anomalies" element={
            <div className="app">
              <Sidebar onLogout={handleLogout} manager={manager} />
              <div className="main-column">
                <TopBar manager={manager} />
                <main>
                  <Anomalies />
                </main>
              </div>
            </div>
          } />
        )}
        
        {loggedIn && (
          <Route path="/risk-analysis" element={
            <div className="app">
              <Sidebar onLogout={handleLogout} manager={manager} />
              <div className="main-column">
                <TopBar manager={manager} />
                <main>
                  <RiskAnalysis />
                </main>
              </div>
            </div>
          } />
        )}
        
        {loggedIn && (
          <Route path="/profile" element={
            <div className="app">
              <Sidebar onLogout={handleLogout} manager={manager} />
              <div className="main-column">
                <TopBar manager={manager} />
                <main>
                  <Profile />
                </main>
              </div>
            </div>
          } />
        )}
        
        {loggedIn && (
          <Route path="/notifications" element={
            <div className="app">
              <Sidebar onLogout={handleLogout} manager={manager} />
              <div className="main-column">
                <TopBar manager={manager} />
                <main>
                  <Notifications />
                </main>
              </div>
            </div>
          } />
        )}
      </Routes>
    </BrowserRouter>
  );
}

export default App;
