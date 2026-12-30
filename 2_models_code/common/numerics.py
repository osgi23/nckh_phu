"""Equations (7)-(12), corrected cluster indices; all arrays are float64."""
from dataclasses import dataclass, field
import numpy as np
from scipy.spatial.distance import cdist

EPS = 1e-12

@dataclass
class ClusterResult:
    centers: np.ndarray
    membership: np.ndarray
    typicality: np.ndarray | None = None
    objective: float = 0.0
    iterations: int = 0
    params: dict = field(default_factory=dict)
    trace: list = field(default_factory=list)
    diagnostics: dict = field(default_factory=dict)

    def labels(self, rule="membership"):
        if rule == "typicality" and self.typicality is not None:
            return np.argmax(self.typicality, axis=1)
        return np.argmax(self.membership, axis=1)

def squared_distance(X, centers):
    return cdist(X, centers, metric="sqeuclidean")

def metric_squared_distance(X, centers, metric_weights=None):
    """Squared distance under optional per-cluster diagonal metric A (k, d)."""
    if metric_weights is None:
        return squared_distance(X, centers)
    n = len(X)
    k = len(centers)
    d2 = np.empty((n, k), dtype=np.float64)
    for j in range(k):
        diff = X - centers[j]
        d2[:, j] = (diff * diff) @ metric_weights[j]
    return np.maximum(d2, 0.0)

def update_diag_metric(X, centers, weights, cov_reg=0.15, max_cond=50.0):
    """Regularized per-cluster diagonal Mahalanobis weights A_kj (prod_j A_kj = 1).

    Uses PFCM weights W_ik = a*u_ik^w + b*t_ik^eta so outliers (low t_ik) do
    not inflate cluster variances. cov_reg in [0, 1] shrinks toward isotropic
    variance (cov_reg = 1.0 recovers exact Euclidean distance A_kj = 1).
    """
    k, d = centers.shape
    if d <= 1 or cov_reg >= 1.0:
        return np.ones((k, d), dtype=np.float64)
    w_sum = np.maximum(weights.sum(axis=0), EPS)
    var = np.empty((k, d), dtype=np.float64)
    for j in range(k):
        diff = X - centers[j]
        var[j] = (weights[:, j] @ (diff * diff)) / w_sum[j]
    iso = np.maximum(var.mean(axis=1, keepdims=True), 1e-8)
    var_reg = (1.0 - cov_reg) * var + cov_reg * iso
    vmax = np.maximum(var_reg.max(axis=1, keepdims=True), 1e-8)
    var_reg = np.maximum(var_reg, vmax / max_cond)
    det_root = np.exp(np.mean(np.log(var_reg), axis=1, keepdims=True))
    return det_root / var_reg

def memberships(d2, w):
    if not np.isfinite(w) or w <= 1:
        raise ValueError("w must be finite and > 1.")
    # Log normalization prevents overflow close to w=1.
    log_u = -np.log(np.maximum(d2, EPS)) / (w - 1)
    log_u -= log_u.max(axis=1, keepdims=True)
    u = np.exp(log_u)
    u /= u.sum(axis=1, keepdims=True)
    zeros = d2 <= EPS
    hit = zeros.any(axis=1)
    # Coincident centers share the mass; do not arbitrarily prefer one.
    u[hit] = zeros[hit] / zeros[hit].sum(axis=1, keepdims=True)
    return u

def gamma_values(u, d2, w, scale):
    return np.maximum(scale * (u**w * d2).sum(axis=0) /
                      np.maximum((u**w).sum(axis=0), EPS), EPS)

def typicalities(d2, gamma, b, eta):
    if b <= 0 or eta <= 1:
        raise ValueError("b > 0 and eta > 1 are required.")
    log_ratio = (np.log(np.maximum(b*d2, EPS)) - np.log(gamma)[None, :])/(eta-1)
    t = np.exp(-np.logaddexp(0, log_ratio))
    t[d2 <= EPS] = 1.0
    return t

def weighted_centers(X, weights, old):
    total = weights.sum(axis=0)
    centers = weights.T @ X / np.maximum(total[:, None], EPS)
    centers[total <= EPS] = old[total <= EPS]
    return centers

def pfcm_step(X, centers, params, gamma=None, metric_weights=None):
    """One inner iteration: U,T from current V -> update V once."""
    a, b, w, eta = (params[q] for q in ("a", "b", "w", "eta"))
    if a <= 0 or b <= 0 or w <= 1 or eta <= 1:
        raise ValueError("Invalid PFCM parameters.")
    d2 = metric_squared_distance(X, centers, metric_weights)
    u = memberships(d2, w)
    if gamma is None:
        gamma = gamma_values(u, d2, w, params["gamma_scale"])
    t = typicalities(d2, gamma, b, eta)
    new = weighted_centers(X, a*u**w + b*t**eta, centers)
    return new, gamma

def pfcm_step_lfw(X, centers, params, gamma=None, metric_weights=None,
                  cov_reg=0.15, max_cond=50.0):
    """One LFW-PFCM iteration: update centers and per-cluster diagonal metric."""
    a, b, w, eta = (params[q] for q in ("a", "b", "w", "eta"))
    if a <= 0 or b <= 0 or w <= 1 or eta <= 1:
        raise ValueError("Invalid PFCM parameters.")
    d2 = metric_squared_distance(X, centers, metric_weights)
    u = memberships(d2, w)
    if gamma is None:
        gamma = gamma_values(u, d2, w, params["gamma_scale"])
    t = typicalities(d2, gamma, b, eta)
    weights = a*u**w + b*t**eta
    new = weighted_centers(X, weights, centers)
    new_mw = update_diag_metric(X, new, weights, cov_reg=cov_reg, max_cond=max_cond)
    return new, gamma, new_mw

def final_state(X, centers, params, gamma=None, metric_weights=None):
    d2 = metric_squared_distance(X, centers, metric_weights)
    u = memberships(d2, params["w"])
    if gamma is None:
        gamma = gamma_values(u, d2, params["w"], params["gamma_scale"])
    t = typicalities(d2, gamma, params["b"], params["eta"])
    objective = ((params["a"]*u**params["w"] + params["b"]*t**params["eta"])*d2).sum()
    objective += (gamma * ((1-t)**params["eta"]).sum(axis=0)).sum()
    return u, t, float(objective), gamma

def report_data_centers(result, X):
    """For a method that clusters a transformed space: give the centres as PFCM
    weighted means of the rows of X, which figures and centre errors expect. The
    centres used by the method move to diagnostics["search_space_centers"]."""
    p = result.params
    W = p["a"]*result.membership**p["w"] + p["b"]*result.typicality**p["eta"]
    result.diagnostics["search_space_centers"] = result.centers.tolist()
    result.centers = (W.T@X)/np.maximum(W.sum(axis=0), EPS)[:, None]
    return result

def stopping_measure(previous, current, shift, criterion, mode):
    if criterion not in ("objective", "centers") or mode not in ("absolute", "relative"):
        raise ValueError("Invalid stopping criterion/mode.")
    delta = abs(current-previous)
    measure = delta/max(abs(previous), EPS) if mode == "relative" else delta
    return (shift if criterion == "centers" else measure), delta

def solve_fcm(X, centers, w=2.0, max_iter=100, tol=1e-6,
              stop_criterion="objective", stop_mode="absolute"):
    if max_iter < 1 or not np.isfinite(tol) or tol < 0:
        raise ValueError("max_iter >= 1 and finite tol >= 0 required.")
    centers = centers.copy()
    d2 = squared_distance(X, centers)
    u = memberships(d2, w)
    previous = float((u**w*d2).sum())
    trace = []
    for iteration in range(1, max_iter+1):
        new = weighted_centers(X, u**w, centers)
        shift = float(np.max(np.abs(new-centers)))
        centers = new
        d2 = squared_distance(X, centers)
        u = memberships(d2, w)
        objective = float((u**w*d2).sum())
        measure, delta = stopping_measure(previous, objective, shift, stop_criterion, stop_mode)
        trace.append({"iteration": iteration, "objective": objective, "center_shift": shift,
                      "objective_change": delta, "stopping_measure": measure})
        if measure <= tol:
            break
        previous = objective
    return ClusterResult(centers, u, objective=objective, iterations=iteration,
                         params={"w": w}, trace=trace,
                         diagnostics={"converged": measure <= tol,
                                      "stop_criterion": stop_criterion, "stop_mode": stop_mode,
                                      "stop_reason": "tolerance" if measure <= tol else "max_iter"})

def solve_pfcm(X, centers, cfg):
    params = {q: float(cfg[q]) for q in ("a", "b", "w", "eta", "gamma_scale")}
    if not all(np.isfinite(v) for v in params.values()) or params["gamma_scale"] <= 0:
        raise ValueError("Finite PFCM parameters and gamma_scale > 0 required.")
    if cfg["max_iter"] < 1 or not np.isfinite(cfg["tol"]) or cfg["tol"] < 0:
        raise ValueError("max_iter >= 1 and finite tol >= 0 required.")
    metric_mode = cfg.get("metric_mode", "euclidean")
    if metric_mode not in ("euclidean", "diag_mahalanobis"):
        raise ValueError("metric_mode: euclidean or diag_mahalanobis.")
    cov_reg = float(cfg.get("cov_reg", 0.15))
    max_cond = float(cfg.get("max_cond", 50.0))
    if not (0.0 <= cov_reg <= 1.0) or not np.isfinite(max_cond) or max_cond < 1.0:
        raise ValueError("cov_reg in [0, 1] and max_cond >= 1 required.")
    criterion = cfg.get("stop_criterion", "objective")
    mode = cfg.get("stop_mode", "absolute")
    centers = centers.copy()
    mw = np.ones_like(centers, dtype=np.float64) if metric_mode == "diag_mahalanobis" else None
    _, _, previous, initial_gamma = final_state(X, centers, params, metric_weights=mw)
    gamma = initial_gamma if cfg["gamma_refresh"] == "fixed" else None
    trace = []
    for iteration in range(1, cfg["max_iter"]+1):
        if cfg["gamma_refresh"] == "each_step":
            gamma = None
        if metric_mode == "diag_mahalanobis":
            new, gamma, mw = pfcm_step_lfw(
                X, centers, params, gamma, metric_weights=mw,
                cov_reg=cov_reg, max_cond=max_cond)
        else:
            new, gamma = pfcm_step(X, centers, params, gamma)
        shift = float(np.max(np.abs(new-centers)))
        centers = new
        u, t, objective, final_gamma = final_state(
            X, centers, params, gamma if cfg["gamma_refresh"] == "fixed" else None,
            metric_weights=mw)
        measure, delta = stopping_measure(previous, objective, shift, criterion, mode)
        trace.append({"iteration": iteration, "objective": objective, "center_shift": shift,
                      "objective_change": delta, "stopping_measure": measure})
        if measure <= cfg["tol"]:
            break
        previous = objective
    diag = {"converged": measure <= cfg["tol"], "gamma": final_gamma.tolist(),
            "stop_criterion": criterion, "stop_mode": mode,
            "stop_reason": "tolerance" if measure <= cfg["tol"] else "max_iter",
            "metric_mode": metric_mode}
    if metric_mode == "diag_mahalanobis":
        diag["cov_reg"] = cov_reg
        diag["max_cond"] = max_cond
        diag["metric_weights"] = mw.tolist()
    return ClusterResult(centers, u, t, objective, iteration, params, trace, diag)

def random_partition_centers(X, k, rng, w):
    """Unspecified baseline initialization: normalized random membership."""
    u = rng.random((len(X), k))
    u /= u.sum(axis=1, keepdims=True)
    fallback = X[rng.choice(len(X), k, replace=False)]
    return weighted_centers(X, u**w, fallback)
