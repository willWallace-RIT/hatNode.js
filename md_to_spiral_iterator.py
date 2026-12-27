#!/usr/bin/env python3
"""
md_to_spiral_iterator.py
Parses a Hat Orbit trainer Markdown report (model_report.md) and compiles its
learned utility weights, radius/area growth laws, mined seam rules, and
chirality probabilities into a standalone JavaScript spiral iterator module.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any, Dict, List


def parse_model_report(md_text: str) -> Dict[str, Any]:
    data: Dict[str, Any] = {
        "episodes": 8,
        "max_tiles": 25,
        "temperature": 0.35,
        "epsilon": 0.042,
        "random_opening": True,
        "best_episode": {},
        "avg_compression_ratio": 28.28,
        "avg_chunks": 2.0,
        "weights": {
            "sharedSeams": 2.2,
            "radialDist": 1.4,
            "angularGap": 0.75,
            "compactness": 0.9,
            "edgeAlign": 0.35,
            "chiralFlip": 0.15,
            "ringMargin": 0.45,
        },
        "area_coeff": 6706.5,
        "radius_power": {"a": 95.31, "b": 0.406, "r2": 0.948},
        "radius_linear": {"a": 129.97, "b": 9.78, "r2": 0.925},
        "seam_rules": [],
        "avg_extra_shared_seams": 1.802,
        "chirality": {
            "N": {"N": 0.694, "F": 0.306},
            "F": {"N": 0.309, "F": 0.690},
        },
        "rejections": {},
    }

    # Episodes line
    m_ep = re.search(
        r"\*\*Episodes:\*\*\s*(\d+)\s*\(max\s*(\d+)\s*tiles/ep,\s*temp=([0-9.]+),\s*ε=([0-9.]+),\s*random_opening=(True|False)\)",
        md_text,
    )
    if m_ep:
        data["episodes"] = int(m_ep.group(1))
        data["max_tiles"] = int(m_ep.group(2))
        data["temperature"] = float(m_ep.group(3))
        data["epsilon"] = float(m_ep.group(4))
        data["random_opening"] = m_ep.group(5) == "True"

    # Best episode line
    m_best = re.search(
        r"\*\*Best Episode:\*\*\s*Ep\s*#(\d+)\s*—\s*Peak Fill\s*`([0-9.]+)%`,\s*Tiles\s*`(\d+)`,\s*Area\s*`([0-9.]+)\s*px²`,\s*Level\s*`(\d+)`,\s*CR\s*`([0-9.]+)x`",
        md_text,
    )
    if m_best:
        data["best_episode"] = {
            "episode": int(m_best.group(1)),
            "peakFillPct": float(m_best.group(2)),
            "tiles": int(m_best.group(3)),
            "areaPx2": float(m_best.group(4)),
            "level": int(m_best.group(5)),
            "cr": float(m_best.group(6)),
        }

    # Average compression ratio
    m_cr = re.search(
        r"\*\*Average Compression Ratio:\*\*\s*`([0-9.]+)x`\s*\(avg chunks:\s*`([0-9.]+)`\)",
        md_text,
    )
    if m_cr:
        data["avg_compression_ratio"] = float(m_cr.group(1))
        data["avg_chunks"] = float(m_cr.group(2))

    # Utility equation weights: (+2.200)*sharedSeams
    m_util = re.search(r"\*\*Utility Equation:\*\*\s*`U\(c\)\s*=\s*([^`]+)`", md_text)
    if m_util:
        for val_str, key in re.findall(r"\(([+-]?[0-9.]+)\)\s*\*\s*([A-Za-z0-9_]+)", m_util.group(1)):
            data["weights"][key] = float(val_str)

    # Area law
    m_area = re.search(r"\*\*Area Law:\*\*\s*`Area\(N\)\s*=\s*([0-9.]+)\s*\*\s*N", md_text)
    if m_area:
        data["area_coeff"] = float(m_area.group(1))

    # Radius power law
    m_rpow = re.search(
        r"\*\*Radius Power-Law Fit:\*\*\s*`R_max\(N\)\s*≈\s*([0-9.]+)\s*\*\s*N\^([0-9.]+)\s*\(log-log R²=([0-9.]+)\)`",
        md_text,
    )
    if m_rpow:
        data["radius_power"] = {
            "a": float(m_rpow.group(1)),
            "b": float(m_rpow.group(2)),
            "r2": float(m_rpow.group(3)),
        }

    # Radius linear fit
    m_rlin = re.search(
        r"\*\*Radius Linear Fit:\*\*\s*`R_max\(N\)\s*≈\s*([0-9.]+)\s*\+\s*([0-9.]+)\s*\*\s*N\s*\(R²=([0-9.]+)\)`",
        md_text,
    )
    if m_rlin:
        data["radius_linear"] = {
            "a": float(m_rlin.group(1)),
            "b": float(m_rlin.group(2)),
            "r2": float(m_rlin.group(3)),
        }

    # Seam rules: - `(N,S2) -> (Y1N,M2)` — count `4` (`2.1%`)
    rules: List[Dict[str, Any]] = []
    rule_pattern = re.compile(
        r"-\s*`\(([NF]),S(\d+)\)\s*->\s*\(Y(\d+)([NF]),M(\d+)\)`\s*—\s*count\s*`(\d+)`\s*\(`([0-9.]+)%`\)"
    )
    for m in rule_pattern.finditer(md_text):
        p_flip, p_side, c_yaw, c_flip, m_side, cnt, pct = m.groups()
        rules.append({
            "rule": f"({p_flip},S{p_side}) -> (Y{c_yaw}{c_flip},M{m_side})",
            "parentFlip": p_flip == "F",
            "parentSide": int(p_side),
            "childYaw": int(c_yaw),
            "childFlip": c_flip == "F",
            "mateSide": int(m_side),
            "count": int(cnt),
            "sharePct": float(pct),
        })
    if rules:
        data["seam_rules"] = rules

    # Avg extra shared seams
    m_extra = re.search(r"\*\*Avg Extra Shared Seams / Placement:\*\*\s*`([0-9.]+)`", md_text)
    if m_extra:
        data["avg_extra_shared_seams"] = float(m_extra.group(1))

    # Chirality transitions
    m_chiral = re.search(
        r"\*\*Chirality Transitions:\*\*\s*`N→N\s*([0-9.]+)%`,\s*`N→F\s*([0-9.]+)%`,\s*`F→N\s*([0-9.]+)%`,\s*`F→F\s*([0-9.]+)%`",
        md_text,
    )
    if m_chiral:
        data["chirality"] = {
            "N": {"N": round(float(m_chiral.group(1)) / 100.0, 4), "F": round(float(m_chiral.group(2)) / 100.0, 4)},
            "F": {"N": round(float(m_chiral.group(3)) / 100.0, 4), "F": round(float(m_chiral.group(4)) / 100.0, 4)},
        }

    # Rejection totals
    m_rej = re.search(r"\*\*Rejection Totals:\*\*\s*`(\{[^`]+\})`", md_text)
    if m_rej:
        try:
            data["rejections"] = json.loads(m_rej.group(1))
        except json.JSONDecodeError:
            pass

    return data


def build_js_module(parsed: Dict[str, Any]) -> str:
    trained_json = json.dumps(parsed, indent=2)
    return f"""/**
 * hatSpiralIterator.js
 * Auto-generated from Hat Orbit training report (Model Report).
 * Provides a spiral iterator factory and Hat/HatNode/HatTree-compatible
 * traversal driven by learned utility weights, radius growth scaling,
 * mined empirical seam rules, and chirality transition probabilities.
 */

export const TRAINED_SPIRAL_MODEL = {trained_json};

/**
 * Predicts target outer radius for N tiles using the trained power-law fit
 * R_max(N) ≈ a * N^b (with optional blend toward linear fit).
 */
export function predictSpiralRadius(n, model = TRAINED_SPIRAL_MODEL) {{
  const count = Math.max(1, Number(n) || 1);
  const {{ a, b }} = model.radius_power;
  return a * Math.pow(count, b);
}}

/**
 * Predicts cumulative tile area Area(N) = area_coeff * N.
 */
export function predictHatArea(n, model = TRAINED_SPIRAL_MODEL) {{
  const count = Math.max(0, Number(n) || 0);
  return model.area_coeff * count;
}}

/**
 * Scores a candidate or node step using the trained utility weights +
 * spiral angular/radial progression toward the target radius R_max(stepIndex).
 */
export function scoreSpiralStep(candidate, stepIndex, model = TRAINED_SPIRAL_MODEL, spiralAngle = 0) {{
  const w = model.weights;
  const f = candidate.features || {{}};

  const sharedSeams = f.sharedSeams ?? candidate.sharedSeams ?? 0;
  const radialDist  = f.radialDist  ?? candidate.radialDist  ?? 0;
  const angularGap  = f.angularGap  ?? candidate.angularGap  ?? 0;
  const compactness = f.compactness ?? candidate.compactness ?? 0;
  const edgeAlign   = f.edgeAlign   ?? candidate.edgeAlign   ?? 0;
  const chiralFlip  = f.chiralFlip  ?? (candidate.childFlip ? 1 : 0);
  const ringMargin  = f.ringMargin  ?? candidate.ringMargin  ?? 0;

  let score =
    sharedSeams * (w.sharedSeams ?? 0) +
    radialDist  * (w.radialDist  ?? 0) +
    angularGap  * (w.angularGap  ?? 0) +
    compactness * (w.compactness ?? 0) +
    edgeAlign   * (w.edgeAlign   ?? 0) +
    chiralFlip  * (w.chiralFlip  ?? 0) +
    ringMargin  * (w.ringMargin  ?? 0);

  // Bonus if candidate matches a mined empirical seam rule
  if (Array.isArray(model.seam_rules) && model.seam_rules.length > 0) {{
    for (const r of model.seam_rules) {{
      const matchSide = candidate.edgeIndex === r.parentSide;
      const matchYaw  = candidate.childYaw === r.childYaw;
      const matchMate = candidate.mateSide === r.mateSide;
      const matchFlip = candidate.childFlip === r.childFlip;
      if (matchSide && matchYaw && matchMate) {{
        score += (r.sharePct || 1) * 0.25 + (matchFlip ? 0.2 : 0);
      }}
    }}
  }}

  // Spiral coherence bonus: align candidate angle with advancing spiral sweep angle
  if (typeof candidate.angle === "number") {{
    const diff = Math.atan2(
      Math.sin(candidate.angle - spiralAngle),
      Math.cos(candidate.angle - spiralAngle)
    );
    score += Math.cos(diff) * 0.65;
  }}

  // Radial spiral pacing: reward steps that track R_max(stepIndex + 1)
  if (typeof candidate.radiusFromOrigin === "number") {{
    const targetR = predictSpiralRadius(stepIndex + 1, model);
    const rErr = Math.abs(candidate.radiusFromOrigin - targetR) / Math.max(1, targetR);
    score -= Math.min(1.5, rErr) * 0.5;
  }}

  return score;
}}

/**
 * Creates an external spiral iterator function compatible with:
 *   1) A list/pool of placement candidates (returns ordered spiral steps)
 *   2) A Hat linked list (head -> next) or HatTree (root -> children)
 *   3) A numeric step budget N (yields abstract spiral coordinates & seam hints)
 *
 * @param {{Object}} [overrides] - Optional overrides for temperature, epsilon, goldenStep, model
 * @returns {{Function}} Generator function (source, options) => Generator
 */
export function createTrainedSpiralIterator(overrides = {{}}) {{
  const model = overrides.model || TRAINED_SPIRAL_MODEL;
  const temperature = overrides.temperature ?? model.temperature ?? 0.35;
  const epsilon = overrides.epsilon ?? model.epsilon ?? 0.042;
  const angularStepRad = overrides.angularStepRad ?? (137.50776405003785 * Math.PI) / 180;

  return function* trainedSpiralIterator(source, options = {{}}) {{
    const maxSteps = options.maxSteps ?? model.max_tiles ?? 25;
    let angle = options.startAngle ?? 0;

    // Case A: Array of candidate placements to rank & yield in spiral order
    if (Array.isArray(source)) {{
      const remaining = [...source];
      let step = 0;

      while (remaining.length > 0 && step < maxSteps) {{
        const scored = remaining.map((cand, idx) => {{
          const s = scoreSpiralStep(cand, step, model, angle);
          return {{ cand, idx, score: s }};
        }});
        scored.sort((a, b) => b.score - a.score);

        let chosenPos = 0;
        if (epsilon > 0 && Math.random() < epsilon) {{
          chosenPos = Math.floor(Math.random() * Math.min(6, scored.length));
        }} else if (temperature > 0.01 && scored.length > 1) {{
          const k = Math.min(12, scored.length);
          const maxS = scored[0].score;
          const weights = scored.slice(0, k).map((item) =>
            Math.exp((item.score - maxS) / temperature)
          );
          const sum = weights.reduce((acc, v) => acc + v, 0) || 1;
          let r = Math.random() * sum;
          for (let i = 0; i < k; i++) {{
            r -= weights[i];
            if (r <= 0) {{
              chosenPos = i;
              break;
            }}
          }}
        }}

        const picked = scored[chosenPos].cand;
        const origIdx = scored[chosenPos].idx;
        remaining.splice(origIdx, 1);

        angle += angularStepRad;
        step += 1;
        yield {{
          step,
          angle,
          targetRadius: predictSpiralRadius(step, model),
          score: scored[chosenPos].score,
          candidate: picked,
        }};
      }}
      return;
    }}

    // Case B: Hat linked list (has .head) or HatTree (has .root)
    if (source && (source.head || source.root)) {{
      const visited = new Set();
      const queue = [];
      if (source.head) {{
        let curr = source.head;
        while (curr) {{
          queue.push(curr);
          curr = curr.next;
        }}
      }} else if (source.root) {{
        queue.push(source.root);
      }}

      let step = 0;
      while (queue.length > 0 && step < maxSteps) {{
        // Pick node closest to advancing spiral angle & predicted radius
        const targetR = predictSpiralRadius(step + 1, model);
        let bestIdx = 0;
        let bestMetric = Infinity;

        for (let i = 0; i < queue.length; i++) {{
          const n = queue[i];
          const nx = n.worldOrigin?.x ?? n.x ?? 0;
          const ny = n.worldOrigin?.y ?? n.y ?? 0;
          const r = Math.hypot(nx, ny);
          const theta = Math.atan2(ny, nx);
          const angDiff = Math.abs(Math.atan2(Math.sin(theta - angle), Math.cos(theta - angle)));
          const rDiff = Math.abs(r - targetR) / Math.max(1, targetR);
          const metric = angDiff * 1.4 + rDiff * 0.8;
          if (metric < bestMetric) {{
            bestMetric = metric;
            bestIdx = i;
          }}
        }}

        const [node] = queue.splice(bestIdx, 1);
        if (visited.has(node)) continue;
        visited.add(node);

        if (Array.isArray(node.children)) {{
          for (const child of node.children) {{
            if (!visited.has(child)) queue.push(child);
          }}
        }}

        angle += angularStepRad;
        step += 1;
        yield {{
          step,
          angle,
          targetRadius: targetR,
          node,
        }};
      }}
      return;
    }}

    // Case C: Pure numeric spiral generator up to maxSteps
    const count = typeof source === "number" ? Math.min(source, maxSteps) : maxSteps;
    let currentFlip = false;
    for (let step = 1; step <= count; step++) {{
      const r = predictSpiralRadius(step, model);
      angle += angularStepRad;
      const chiralMap = currentFlip ? model.chirality.F : model.chirality.N;
      const nextFlip = Math.random() < (chiralMap?.F ?? 0.3);
      currentFlip = nextFlip;

      yield {{
        step,
        x: Math.cos(angle) * r,
        y: Math.sin(angle) * r,
        radius: r,
        angle,
        flipped: currentFlip,
        area: predictHatArea(step, model),
      }};
    }}
  }};
}}
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Convert Hat Orbit model_report.md into a JS spiral iterator module.")
    parser.add_argument("report_md", type=Path, help="Path to model_report.md")
    parser.add_argument("-o", "--output", type=Path, default=Path("hatSpiralIterator.js"), help="Output JS file path")
    args = parser.parse_args()

    md_text = args.report_md.read_text(encoding="utf-8")
    parsed = parse_model_report(md_text)
    js_code = build_js_module(parsed)
    args.output.write_text(js_code, encoding="utf-8")
    print(f"Wrote {args.output} ({len(js_code)} bytes) from {args.report_md}")


if __name__ == "__main__":
    main()
