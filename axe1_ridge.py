import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.model_selection import KFold, cross_val_score
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_absolute_error, mean_squared_error

# ---- Load data ----
train = pd.read_csv("train_axe1.csv")
test = pd.read_csv("test_axe1.csv")

features = ["avg_gpi_3m", "avg_prod_3m", "qual_stability_std_3m", "current_gpi"]
target = "target_gpi_next_month"

train["qual_stability_std_3m"] = train["qual_stability_std_3m"].fillna(0)
test["qual_stability_std_3m"] = test["qual_stability_std_3m"].fillna(0)

X_train, y_train = train[features], train[target]
X_test, y_test = test[features], test[target]

scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train)
X_test_scaled = scaler.transform(X_test)

# ---- Linear Regression (existing baseline for comparison) ----
lr = LinearRegression()
lr.fit(X_train_scaled, y_train)
pred_lr = lr.predict(X_test_scaled)
mae_lr = mean_absolute_error(y_test, pred_lr)
rmse_lr = np.sqrt(mean_squared_error(y_test, pred_lr))

# ---- Ridge Regression — try a few alpha (regularization strength) values ----
print("=== Ridge Regression: testing different alpha values ===")
alphas = [0.1, 1.0, 5.0, 10.0, 50.0]
kf = KFold(n_splits=5, shuffle=True, random_state=42)

best_alpha = None
best_cv_rmse = np.inf

for alpha in alphas:
    ridge = Ridge(alpha=alpha)
    cv_rmse = np.sqrt(-cross_val_score(ridge, X_train_scaled, y_train, cv=kf, scoring="neg_mean_squared_error"))
    print(f"alpha={alpha:>5} -> CV RMSE mean={cv_rmse.mean():.2f}, std={cv_rmse.std():.2f}")
    if cv_rmse.mean() < best_cv_rmse:
        best_cv_rmse = cv_rmse.mean()
        best_alpha = alpha

print(f"\nBest alpha by CV RMSE: {best_alpha}")
print()

# ---- Train final Ridge model with best alpha, evaluate on test set ----
ridge_final = Ridge(alpha=best_alpha)
ridge_final.fit(X_train_scaled, y_train)
pred_ridge = ridge_final.predict(X_test_scaled)

mae_ridge = mean_absolute_error(y_test, pred_ridge)
rmse_ridge = np.sqrt(mean_squared_error(y_test, pred_ridge))

print("=== Comparison on test set ===")
print(f"Linear Regression -> MAE: {mae_lr:.4f}, RMSE: {rmse_lr:.4f}")
print(f"Ridge (alpha={best_alpha}) -> MAE: {mae_ridge:.4f}, RMSE: {rmse_ridge:.4f}")
print()

print("=== Coefficient comparison ===")
for f, c_lr, c_ridge in zip(features, lr.coef_, ridge_final.coef_):
    print(f"  {f}: Linear={c_lr:.4f}  Ridge={c_ridge:.4f}")

# ---- Cross-validation stability check with Ridge ----
cv_mae_ridge = -cross_val_score(ridge_final, X_train_scaled, y_train, cv=kf, scoring="neg_mean_absolute_error")
cv_rmse_ridge = np.sqrt(-cross_val_score(ridge_final, X_train_scaled, y_train, cv=kf, scoring="neg_mean_squared_error"))

print()
print("=== Ridge cross-validation stability ===")
print(f"MAE  mean={cv_mae_ridge.mean():.2f} std={cv_mae_ridge.std():.2f}")
print(f"RMSE mean={cv_rmse_ridge.mean():.2f} std={cv_rmse_ridge.std():.2f}")
print("(Compare std here to Linear Regression's std=6.45 from earlier — lower std = more stable)")