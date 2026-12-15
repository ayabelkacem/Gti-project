import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_absolute_error, mean_squared_error

# ---- Load data ----
train = pd.read_csv("train_axe1.csv")
test = pd.read_csv("test_axe1.csv")

features = ["avg_gpi_3m", "avg_prod_3m", "qual_stability_std_3m", "current_gpi"]
target = "target_gpi_next_month"

train["qual_stability_std_3m"] = train["qual_stability_std_3m"].fillna(0)
test["qual_stability_std_3m"] = test["qual_stability_std_3m"].fillna(0)

X_train_full = train[features]
y_train_full = train[target]
X_test = test[features]
y_test = test[target]

n_bootstrap = 1000
rng = np.random.default_rng(42)

mae_scores = []
rmse_scores = []

n_rows = len(train)

for i in range(n_bootstrap):
    # Resample training rows with replacement
    sample_idx = rng.integers(0, n_rows, n_rows)
    X_sample = X_train_full.iloc[sample_idx]
    y_sample = y_train_full.iloc[sample_idx]

    # Scale using this bootstrap sample
    scaler = StandardScaler()
    X_sample_scaled = scaler.fit_transform(X_sample)
    X_test_scaled = scaler.transform(X_test)

    # Train and evaluate on the FIXED test set
    model = LinearRegression()
    model.fit(X_sample_scaled, y_sample)
    pred = model.predict(X_test_scaled)

    mae_scores.append(mean_absolute_error(y_test, pred))
    rmse_scores.append(np.sqrt(mean_squared_error(y_test, pred)))

mae_scores = np.array(mae_scores)
rmse_scores = np.array(rmse_scores)

# ---- Compute 95% confidence intervals ----
mae_ci_low, mae_ci_high = np.percentile(mae_scores, [2.5, 97.5])
rmse_ci_low, rmse_ci_high = np.percentile(rmse_scores, [2.5, 97.5])

print(f"=== Bootstrap results ({n_bootstrap} resamples) ===")
print(f"MAE:  mean={mae_scores.mean():.2f}, 95% CI=[{mae_ci_low:.2f}, {mae_ci_high:.2f}]")
print(f"RMSE: mean={rmse_scores.mean():.2f}, 95% CI=[{rmse_ci_low:.2f}, {rmse_ci_high:.2f}]")

# ---- Save results ----
results = pd.DataFrame({"mae": mae_scores, "rmse": rmse_scores})
results.to_csv("axe1_bootstrap_results.csv", index=False)
print("\nSaved: axe1_bootstrap_results.csv")