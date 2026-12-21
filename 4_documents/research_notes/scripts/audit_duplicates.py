"""Kiểm toán: bộ nào ở vòng 3-5 có điểm với >= knn bản sao khác (s_i = 0 trong
self_tuning_affinity cũ), tức bị lỗi đồ thị cắt nhóm điểm trùng ra thành đảo."""
import numpy as np

import kernel_compare as kc
import vong4_compare as v4
import vong5_compare as v5


def zero_scale(X, knn=7):
    from scipy.spatial.distance import cdist
    d = cdist(X, X)
    s = np.partition(d, knn, axis=1)[:, knn]
    return int((s <= 1e-12).sum())


suites = [("vòng 3 held-out (heldout2)", [(p, o, "cdv") for p, o in kc.items("heldout2")]),
          ("vòng 3 xác nhận (fresh3)", [(p, o, "cdv") for p, o in kc.items("fresh3")]),
          ("vòng 4 xác nhận (fresh4)", [(p, o, "v4") for p, o in v4.items("fresh4")]),
          ("vòng 5 xác nhận (fresh5)", [(p, o, "v5") for _, p, o in v5.items("fresh5")])]
for title, items in suites:
    hit = []
    for p, o, kind in items:
        if kind == "cdv":
            X, y, k = kc.load(p, o, v5.CDV1)
        elif kind == "v4":
            X, y, k = v4.load(p, o, v5.CDV1)
        else:
            X, y, k = v5.load(p, o)
        z = zero_scale(X)
        if z:
            hit.append(f"{p} ({z} điểm)")
    print(f"{title}: {len(hit)} bộ bị ảnh hưởng: {', '.join(hit)}")


def old_affinity(X, knn=7):
    """self_tuning_affinity('knn') trước bản sửa 2026-12-21."""
    from scipy.spatial.distance import cdist
    d = cdist(X, X)
    s = np.maximum(np.partition(d, knn, axis=1)[:, knn], 1e-12)
    A = np.exp(-d**2/np.outer(s, s))
    np.fill_diagonal(A, 0.0)
    near = d <= s[:, None]
    np.fill_diagonal(near, False)
    return np.where(near | near.T, A, 0.0), float(np.median(s))


def changed_sets():
    from common.kernel_pfcm import knn_bandwidth, self_tuning_affinity
    out = []
    for title, items in suites:
        for p, o, kind in items:
            X = (kc.load(p, o, v5.CDV1) if kind == "cdv" else
                 v4.load(p, o, v5.CDV1) if kind == "v4" else v5.load(p, o))[0]
            A_old, s_old = old_affinity(X)
            if not np.allclose(A_old, self_tuning_affinity(X, 7, "knn"), atol=0, rtol=0) \
                    or s_old != knn_bandwidth(X):
                out.append((title, p))
    return out


if __name__ == "__main__":
    print("Bộ có đồ thị 7-NN hoặc σ khác sau bản sửa:", changed_sets())
