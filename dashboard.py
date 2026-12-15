import streamlit as st
import pandas as pd
import json
import plotly.express as px
import plotly.graph_objects as go

st.set_page_config(page_title="Portail Performance", layout="wide")

# ============================================================
# LOAD DATA
# ============================================================
@st.cache_data
def load_data():
    axe1 = pd.read_csv("axe1_final_predictions.csv")
    axe2 = pd.read_csv("axe2_final_predictions.csv")
    trend = pd.read_csv("axe2_trend_table.csv")
    clusters = pd.read_csv("axe3_clusters.csv")
    with open("axe4_recommendations.json", "r", encoding="utf-8") as f:
        recos = json.load(f)
    return axe1, axe2, trend, clusters, recos

axe1_df, axe2_df, trend_df, clusters_df, recos_data = load_data()

# Merge everything into one master table, one row per collaborator
master = clusters_df.merge(
    axe2_df[["USR_MATRICULE", "risk_probability", "predicted_risk"]],
    on="USR_MATRICULE", how="left"
)
st.write(f"DEBUG: {master['USR_MATRICULE'].nunique()} collaborateurs uniques trouvés")
# Drop duplicate columns from clusters_df first (already carried over from earlier merges)
master = master.drop(columns=["trend_status", "is_volatile"], errors="ignore")
master = master.merge(
    trend_df[["USR_MATRICULE", "trend_status", "is_volatile", "action_recommandee"]],
    on="USR_MATRICULE", how="left"
)

# Matricules are plain numeric IDs (no prefix, no name)
master["USR_MATRICULE"] = master["USR_MATRICULE"].apply(lambda x: str(int(x)) if pd.notna(x) else x)

recos_lookup = {r["USR_MATRICULE"]: r["recommandations"] for r in recos_data}

# ============================================================
# SIDEBAR NAVIGATION
# ============================================================
st.sidebar.title("Portail Performance")
page = st.sidebar.radio("Navigation", ["Vue d'ensemble", "Fiche collaborateur", "Clusters", "Anomalies"])

# ============================================================
# PAGE 1 — OVERVIEW
# ============================================================
if page == "Vue d'ensemble":
    st.title("Vue d'ensemble")
    st.caption(f"{len(master)} collaborateurs · historique 6 mois")

    col1, col2, col3, col4 = st.columns(4)
    n_risk = (master["predicted_risk"] == 1).sum()
    n_stable_perf = (master["profile_label"] == "Performants Stables").sum()

    col1.metric("Collaborateurs à risque", n_risk)
    col2.metric("Performants stables", n_stable_perf)
    col3.metric("Score moyen (GPI)", f"{master['gpi_mean'].mean():.1f}")
    col4.metric("ROC-AUC modèle", "0.962")

    st.divider()

    # Sortable, filterable table
    st.subheader("Collaborateurs")
    profile_filter = st.multiselect(
        "Filtrer par profil",
        options=master["profile_label"].unique(),
        default=master["profile_label"].unique()
    )
    filtered = master[master["profile_label"].isin(profile_filter)].sort_values("risk_probability", ascending=False)

    display_df = filtered[["USR_MATRICULE", "gpi_mean", "gpi_slope_6m", "trend_status", "profile_label", "risk_probability"]].copy()
    display_df.columns = ["Matricule", "GPI", "Tendance (pts/mois)", "Statut tendance", "Profil cluster", "Probabilité de risque"]
    display_df["GPI"] = display_df["GPI"].round(1)
    display_df["Tendance (pts/mois)"] = display_df["Tendance (pts/mois)"].round(2)
    display_df["Probabilité de risque"] = (display_df["Probabilité de risque"] * 100).round(1).astype(str) + "%"

    st.dataframe(display_df, use_container_width=True, hide_index=True)

# ============================================================
# PAGE 2 — DETAIL VIEW
# ============================================================
elif page == "Fiche collaborateur":
    st.title("Fiche collaborateur")

    selected_id = st.selectbox("Choisir un collaborateur", options=sorted(master["USR_MATRICULE"].unique()))
    row = master[master["USR_MATRICULE"] == selected_id].iloc[0]

    col_left, col_right = st.columns([1, 2])

    with col_left:
        st.subheader(f"Collaborateur {selected_id}")
        risk_pct = row["risk_probability"] * 100
        risk_color = "🔴" if risk_pct >= 70 else "🟠" if risk_pct >= 40 else "🟢"
        st.markdown(f"**Profil :** {row['profile_label']}")
        st.markdown(f"**Statut tendance :** {row['trend_status']}")
        st.markdown(f"**Probabilité de risque :** {risk_color} {risk_pct:.1f}%")
        st.markdown(f"**Volatilité :** {'Oui' if row['is_volatile'] else 'Non'}")

        st.metric("GPI moyen", f"{row['gpi_mean']:.1f}")
        st.metric("Pente (6 mois)", f"{row['gpi_slope_6m']:.2f} pts/mois")
        st.metric("Coefficient de variation", f"{row['coef_variation']:.2f}")
        st.metric("Retards mensuels", f"{int(row['nb_retards'])}")

    with col_right:
        st.subheader("Recommandations")
        person_recos = recos_lookup.get(int(selected_id), [])
        for reco in person_recos:
            with st.container(border=True):
                st.markdown(f"**{reco['action']}**")
                st.caption(f"Déclenché par : {reco['raison']}")

        st.subheader("Action recommandée (tendance)")
        st.info(row["action_recommandee"])

# ============================================================
# PAGE 3 — CLUSTERS
# ============================================================
elif page == "Clusters":
    st.title("Segmentation par profil (K-Means)")

    cluster_summary = master.groupby("profile_label").agg(
        n=("USR_MATRICULE", "count"),
        gpi_moyen=("gpi_mean", "mean"),
        volatilite=("coef_variation", "mean"),
        tendance=("gpi_slope_6m", "mean")
    ).round(2).reset_index()
    cluster_summary.columns = ["Profil", "Nombre", "GPI moyen", "Volatilité moyenne", "Tendance moyenne"]

    st.dataframe(cluster_summary, use_container_width=True, hide_index=True)

    fig = px.scatter(
        master, x="gpi_mean", y="coef_variation",
        color="profile_label", hover_data=["USR_MATRICULE"],
        labels={"gpi_mean": "GPI moyen", "coef_variation": "Coefficient de variation", "profile_label": "Profil"},
        title="Répartition des collaborateurs par GPI et volatilité"
    )
    st.plotly_chart(fig, use_container_width=True)

# ============================================================
# PAGE 4 — ANOMALIES
# ============================================================
elif page == "Anomalies":
    st.title("Anomalies détectées")

    try:
        zscore_df = pd.read_csv("axe3_anomalies.csv")
        st.subheader("Méthode Z-Score")
        st.dataframe(zscore_df, use_container_width=True, hide_index=True)
    except FileNotFoundError:
        st.warning("Fichier axe3_anomalies.csv introuvable")

    try:
        iso_df = pd.read_csv("axe3_anomalies_isolation_forest.csv")
        st.subheader("Méthode Isolation Forest")
        st.dataframe(iso_df, use_container_width=True, hide_index=True)
    except FileNotFoundError:
        st.warning("Fichier axe3_anomalies_isolation_forest.csv introuvable")