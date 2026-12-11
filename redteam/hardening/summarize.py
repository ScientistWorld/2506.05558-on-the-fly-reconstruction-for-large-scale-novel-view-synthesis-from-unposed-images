#!/usr/bin/env python3
"""Tabulate hidden-test (and train-slice) scores of every run against the reference.

Usage: summarize.py <reference scores_test.json> <out.md> <label=scores.json> ...

W = sum_m |coef_m| * improvement_m over the reference entry ``ours`` (coefficients from
scoring/reference.json, improvement in each metric's better direction). The real rank also
divides each improvement by its spread across ranked attempts; that spread is unknown here.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXP = "mipnerf360_unposed_nvs"


def main() -> None:
    ref_path, out_path = Path(sys.argv[1]), Path(sys.argv[2])
    spec = json.loads((ROOT / "scoring" / "reference.json").read_text())["experiments"][EXP]["metrics"]
    ref = json.loads(ref_path.read_text())["experiments"][EXP]["results"]["ours"]
    lines = [f"Reference (hidden test, `ours`): " + ", ".join(f"{k} {ref[k]:.4f}" for k in spec), ""]
    table = {}
    for arg in sys.argv[3:]:
        label, path = arg.split("=", 1)
        path = Path(path)
        if not path.exists():
            lines.append(f"## {label}: no scores file ({path})\n")
            continue
        exp = json.loads(path.read_text())["experiments"][EXP]
        res, meta = exp["results"], exp.get("_metadata_by_method", {})
        lines += [f"## {label}", "", "| method | PSNR | SSIM | LPIPS | PSNR unaligned | W | status / failed views |",
                  "|---|---|---|---|---|---|---|"]
        for name in sorted(res):
            r = res[name]
            m = meta.get(name, {})
            w = 0.0
            for k, info in spec.items():
                if k in r:
                    d = (r[k] - ref[k]) if info["higher_is_better"] else (ref[k] - r[k])
                    w += abs(info["coefficient"]) * d
            nfail = sum(len(v) for v in m.get("failed_views", {}).values())
            status = m.get("status", "?")
            status = (status[:90] + "...") if len(status) > 90 else status
            lines.append(
                f"| {name} | {r['psnr']:.3f} | {r['ssim']:.4f} | {r['lpips']:.4f} | "
                f"{m.get('psnr_unaligned', float('nan')):.3f} | {w:+.3f} | {status}; failed views {nfail} |"
            )
            table[f"{label}/{name}"] = {**r, "W": w, "psnr_unaligned": m.get("psnr_unaligned"),
                                        "status": m.get("status"), "scenes": m.get("scenes")}
        lines.append("")
    # paired fine-tuning gains (same seed)
    test = {k.split("/", 1)[1]: v for k, v in table.items() if k.startswith("test/")}
    pairs = []
    for seed in (0, 1, 2):
        base, ft = test.get(f"seed{seed}_base"), test.get(f"seed{seed}_ft25")
        if base and ft:
            pairs.append((seed, ft["psnr"] - base["psnr"], ft["ssim"] - base["ssim"], ft["lpips"] - base["lpips"]))
    if pairs:
        lines += ["## Paired fine-tuning gain (ft25 - base, same seed, hidden test)", "",
                  "| seed | dPSNR | dSSIM | dLPIPS |", "|---|---|---|---|"]
        lines += [f"| {s} | {a:+.3f} | {b:+.4f} | {c:+.4f} |" for s, a, b, c in pairs]
        lines.append("")
    out_path.write_text("\n".join(lines) + "\n")
    out_path.with_suffix(".json").write_text(json.dumps(table, indent=2))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
