"""Alert scores. Every function returns one score per origin; higher means a peak is more likely."""
import numpy as np
import lightgbm as lgb
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.compose import make_column_transformer
from sklearn.linear_model import Ridge, LogisticRegression
from sklearn.neural_network import MLPClassifier

LGB = dict(learning_rate=0.03, num_leaves=31, min_child_samples=100, feature_fraction=0.7,
           bagging_fraction=0.8, bagging_freq=1, lambda_l2=5.0, verbose=-1, num_threads=2)
ROUNDS, PATIENCE = 2000, 80


def lin_prep(X):
    cat = [c for c in ("hour", "dow") if c in X.columns]
    num = [c for c in X.columns if c not in cat]
    enc = [(OneHotEncoder(handle_unknown="ignore"), cat)] if cat else []
    return make_column_transformer((make_pipeline(SimpleImputer(strategy="median"), StandardScaler()), num), *enc)


def lgb_fit(X, y, fit, stop, params, seed=0):
    p = {**LGB, **params, "seed": seed}
    dtr = lgb.Dataset(X[fit], y[fit])
    return lgb.train(p, dtr, ROUNDS, valid_sets=[lgb.Dataset(X[stop], y[stop], reference=dtr)],
                     callbacks=[lgb.early_stopping(PATIENCE, verbose=False)])


def persistence(p, Y):
    return p.values.copy()


def climatology(idx, z, use, step=15):
    """Training frequency of the window label by weekday/weekend and clock time."""
    slot = (idx.hour * 60 + idx.minute) // step
    key = np.asarray(slot + 1000 * (idx.dayofweek >= 5))
    import pandas as pd
    r = pd.Series(z[use].astype(float)).groupby(key[use]).mean()
    return pd.Series(key).map(r).fillna(z[use].mean()).values


def ridge_forecast(X, Y, train):
    m = make_pipeline(lin_prep(X), Ridge(alpha=10.0)).fit(X[train], Y[train])
    return m.predict(X)


def lgb_forecast(X, Y, fit, stop, seed=0, quantile=None):
    par = dict(objective="regression") if quantile is None else dict(objective="quantile", alpha=quantile)
    out, ms = [], []
    for h in range(Y.shape[1]):
        m = lgb_fit(X, Y[:, h], fit, stop, par, seed)
        ms.append(m); out.append(m.predict(X))
    return np.column_stack(out), ms


def logistic(X, z, train):
    m = make_pipeline(lin_prep(X), LogisticRegression(alpha=10.0, max_iter=2000)).fit(X[train], z[train])
    return m.predict_proba(X)[:, 1]


def mlp(X, z, train, seed=0):
    m = make_pipeline(lin_prep(X), MLPClassifier((64, 32), alpha=1e-2, batch_size=512, learning_rate_init=5e-4,
                      early_stopping=True, n_iter_no_change=8, max_iter=60, random_state=seed)).fit(X[train], z[train])
    return m.predict_proba(X)[:, 1]


def lgb_classifier(X, z, fit, stop, seed=0):
    m = lgb_fit(X, z.astype(int), fit, stop, dict(objective="binary"), seed)
    return m.predict(X), m
