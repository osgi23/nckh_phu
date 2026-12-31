"""Nghiệm thu lại sau bản sửa knn_distances (2026-12-21).

Tạo các file *_v2.jsonl: chép nguyên bản ghi của các bộ có đồ thị/σ không đổi,
bỏ bản ghi của các bộ bị ảnh hưởng (audit_duplicates.changed_sets) để các
script so sánh chạy lại đúng những bộ đó với cùng seed.
"""
import json
from pathlib import Path

from audit_duplicates import changed_sets

D = Path(__file__).resolve().parent.parent/"data"/"ablation"
FILES = ["vong3_select", "vong3_fresh", "vong4_seen", "vong4_fresh", "vong5_seen", "vong5_fresh"]

changed = sorted({p for _, p in changed_sets()})
(D/"nghiem_thu_v2_changed.json").write_text(json.dumps(changed, indent=1)+"\n")
for name in FILES:
    src, dst = D/f"{name}.jsonl", D/f"{name}_v2.jsonl"
    keep = [l for l in src.read_text().splitlines() if json.loads(l)["dataset"] not in changed]
    dst.write_text("".join(l+"\n" for l in keep))
    total = len(src.read_text().splitlines())
    print(f"{name}: giữ {len(keep)}/{total}, chạy lại {total-len(keep)}")
