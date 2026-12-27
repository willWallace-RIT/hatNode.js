#!/usr/bin/env python3
"""
md_to_spiral_iterator.py
Reads a Hat Orbit training Markdown report (model_report.md) and compiles its
summary formulas (radius growth R_max(N), area law Area(N), mined seam yaw/flip
rules, and chirality rates) into a formula-driven spiral rotation approximator,
an iterator-to-iterator wrapper, and tree+spiral-index helpers for hatNode.js.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any, Dict, List


def parse_model_report(md_text: str) -> Dict[str, Any]:
    parsed: Dict[str, Any] = {
        "temperature": 0.35,
        "epsilon": 0.042,
        "areaCoeff": 6706.5,
        "radiusPower": {"a": 95.31, "b": 0.406, "r2": 0.948},
        "radiusLinear": {"a": 129.97, "b": 9.78, "r2": 0.925},
        "weights": {
            "sharedSeams": 2.2,
            "radialDist": 1.4,
            "angularGap": 0.75,
            "compactness": 0.9,
            "edgeAlign": 0.35,
            "chiralFlip": 0.15,
            "ringMargin": 0.45,
        },
        "seamRules": [
            {"parentFlip": False, "parentSide": 2, "childYaw": 1, "childFlip": False, "mateSide": 2, "count": 4, "sharePct": 2.1},
            {"parentFlip": False, "parentSide": 9, "childYaw": 4, "childFlip": False, "mateSide": 8, "count": 3, "sharePct": 1.6},
            {"parentFlip": False, "parentSide": 2, "childYaw": 5, "childFlip": False, "mateSide": 2, "count": 3, "sharePct": 1.6},
            {"parentFlip": False, "parentSide": 8, "childYaw": 3, "childFlip": False, "mateSide": 9, "count": 2, "sharePct": 1.0},
            {"parentFlip": False, "parentSide": 3, "childYaw": 5, "childFlip": True, "mateSide": 7, "count": 2, "sharePct": 1.0},
            {"parentFlip": False, "parentSide": 2, "childYaw": 0, "childFlip": True, "mateSide": 2, "count": 2, "sharePct": 1.0},
        ],
        "chirality": {
            "N": {"N": 0.694, "F": 0.306},
            "F": {"N": 0.309, "F": 0.690},
        },
    }

    m_temp = re.search(r"temp=([0-9.]+),\s*ε=([0-9.]+)", md_text)
    if m_temp:
        parsed["temperature"] = float(m_temp.group(1))
        parsed["epsilon"] = float(m_temp.group(2))

    m_area = re.search(r"\*\*Area Law:\*\*\s*`Area\(N\)\s*=\s*([0-9.]+)\s*\*\s*N", md_text)
    if m_area:
        parsed["areaCoeff"] = float(m_area.group(1))

    m_rpow = re.search(
        r"\*\*Radius Power-Law Fit:\*\*\s*`R_max\(N\)\s*≈\s*([0-9.]+)\s*\*\s*N\^([0-9.]+)\s*\(log-log R²=([0-9.]+)\)`",
        md_text,
    )
    if m_rpow:
        parsed["radiusPower"] = {
            "a": float(m_rpow.group(1)),
            "b": float(m_rpow.group(2)),
            "r2": float(m_rpow.group(3)),
        }

    m_rlin = re.search(
        r"\*\*Radius Linear Fit:\*\*\s*`R_max\(N\)\s*≈\s*([0-9.]+)\s*\+\s*([0-9.]+)\s*\*\s*N\s*\(R²=([0-9.]+)\)`",
        md_text,
    )
    if m_rlin:
        parsed["radiusLinear"] = {
            "a": float(m_rlin.group(1)),
            "b": float(m_rlin.group(2)),
            "r2": float(m_rlin.group(3)),
        }

    m_util = re.search(r"\*\*Utility Equation:\*\*\s*`U\(c\)\s*=\s*([^`]+)`", md_text)
    if m_util:
        for val_str, key in re.findall(r"\(([+-]?[0-9.]+)\)\s*\*\s*([A-Za-z0-9_]+)", m_util.group(1)):
            parsed["weights"][key] = float(val_str)

    rules: List[Dict[str, Any]] = []
    for p_flip, p_side, c_yaw, c_flip, m_side, cnt, pct in re.findall(
        r"-\s*`\(([NF]),S(\d+)\)\s*->\s*\(Y(\d+)([NF]),M(\d+)\)`\s*—\s*count\s*`(\d+)`\s*\(`([0-9.]+)%`\)",
        md_text,
    ):
        rules.append({
            "parentFlip": p_flip == "F",
            "parentSide": int(p_side),
            "childYaw": int(c_yaw),
            "childFlip": c_flip == "F",
            "mateSide": int(m_side),
            "count": int(cnt),
            "sharePct": float(pct),
        })
    if rules:
        parsed["seamRules"] = rules

    m_chiral = re.search(
        r"\*\*Chirality Transitions:\*\*\s*`N→N\s*([0-9.]+)%`,\s*`N→F\s*([0-9.]+)%`,\s*`F→N\s*([0-9.]+)%`,\s*`F→F\s*([0-9.]+)%`",
        md_text,
    )
    if m_chiral:
        parsed["chirality"] = {
            "N": {"N": round(float(m_chiral.group(1)) / 100.0, 4), "F": round(float(m_chiral.group(2)) / 100.0, 4)},
            "F": {"N": round(float(m_chiral.group(3)) / 100.0, 4), "F": round(float(m_chiral.group(4)) / 100.0, 4)},
        }

    return parsed


def build_spiral_iterator_js(parsed: Dict[str, Any]) -> str:
    model_json = json.dumps(parsed, indent=2)
    return f"""/**
 * hatSpiralIterator.js
 * Generated from training report summary formulas to approximate iterative
 * hat rotation along a spiral index, wrap iterators in an iterator-to-iterator
 * pipeline, and support dual tree + spiral-index access on HatNode structures.
 */

export const REPORT_FORMULA_MODEL = {model_json};

const GOLDEN_ANGLE_RAD = (137.50776405003785 * Math.PI) / 180;

/**
 * Formula-driven iterative rotation approximator for spiral index `k` (0-based).
 * Uses the report's radius law R_max(N), seam rotation steps, and chirality
 * transition weights without running a full packing search.
 */
export function approximateSpiralRotation(spiralIndex, prevFlipped = false, model = REPORT_FORMULA_MODEL) {{
  const k = Math.max(0, Number(spiralIndex) || 0);
  const n = k + 1;

  const rp = model.radiusPower || {{ a: 95.31, b: 0.406 }};
  const rl = model.radiusLinear || {{ a: 129.97, b: 9.78 }};
  const rPower = rp.a * Math.pow(n, rp.b);
  const rLinear = rl.a + rl.b * n;
  // Blend power-law & linear radius growth according to R^2 confidence
  const wPow = rp.r2 ?? 0.948;
  const wLin = rl.r2 ?? 0.925;
  const radius = (rPower * wPow + rLinear * wLin) / Math.max(1e-6, wPow + wLin);

  const angle = k * GOLDEN_ANGLE_RAD;
  const rules = model.seamRules || [];
  const activeRule = rules.length > 0 ? rules[k % rules.length] : null;

  // Approximate 6-fold hexagonal yaw (0..5) from spiral step + seam rule bias
  const ruleYaw = activeRule ? activeRule.childYaw : (k % 6);
  const yaw = (((Math.floor(angle / (Math.PI / 3)) + ruleYaw) % 6) + 6) % 6;

  // Approximate chirality flip using report transition probabilities
  const chiralKey = prevFlipped ? "F" : "N";
  const flipProb = model.chirality?.[chiralKey]?.F ?? 0.3;
  const ruleFlipBias = activeRule && activeRule.childFlip ? 0.15 : 0;
  const phaseWave = 0.5 + 0.5 * Math.sin(k * 1.15);
  const flipped = (phaseWave * 0.65 + ruleFlipBias) < flipProb;

  return {{
    spiralIndex: k,
    n,
    yaw,
    radians: yaw * (Math.PI / 3),
    flipped,
    spiralAngle: angle,
    radius,
    x: Math.cos(angle) * radius,
    y: Math.sin(angle) * radius,
    area: (model.areaCoeff || 6706.5) * n,
    parentSide: activeRule ? activeRule.parentSide : (k % 13),
    mateSide: activeRule ? activeRule.mateSide : ((k + 6) % 13),
  }};
}}

/**
 * Iterator-to-iterator generator: takes an existing iterator, iterable, or
 * array of items/nodes and yields spiral-indexed records with approximated
 * monotile rotation at each step.
 */
export function* makeSpiralIndexIterator(source, options = {{}}) {{
  const model = options.model ?? REPORT_FORMULA_MODEL;
  const startIndex = options.startIndex ?? 0;
  const maxItems = options.maxItems ?? Infinity;

  const iter =
    source && typeof source[Symbol.iterator] === "function"
      ? source[Symbol.iterator]()
      : source && typeof source.next === "function"
        ? source
        : null;

  if (!iter) return;

  let idx = startIndex;
  let yielded = 0;
  let prevFlipped = Boolean(options.initialFlipped);

  while (yielded < maxItems) {{
    const stepResult = iter.next();
    if (stepResult.done) break;

    const rot = approximateSpiralRotation(idx, prevFlipped, model);
    prevFlipped = rot.flipped;

    yield {{
      spiralIndex: idx,
      item: stepResult.value,
      rotation: rot,
    }};

    idx += 1;
    yielded += 1;
  }}
}}

/**
 * Adds a node or value into a HatNode/HatTree while indexing it in a spiral
 * index map (`node.__spiralIndex` / `tree.spiralIndexMap`) so the tree can
 * still be traversed as a tree (`children` / `next`) AND looked up/iterated
 * by spiral index like an array.
 */
export function addToHatTreeBySpiralIndex(treeOrRoot, nodeOrValue, options = {{}}) {{
  const root = treeOrRoot && treeOrRoot.root ? treeOrRoot.root : treeOrRoot;
  if (!root) return null;

  const indexMap =
    (treeOrRoot && treeOrRoot.spiralIndexMap instanceof Map && treeOrRoot.spiralIndexMap) ||
    (root.__spiralIndexMap instanceof Map && root.__spiralIndexMap) ||
    new Map();

  if (treeOrRoot && treeOrRoot.root) treeOrRoot.spiralIndexMap = indexMap;
  root.__spiralIndexMap = indexMap;

  const spiralIndex =
    typeof options.spiralIndex === "number" ? options.spiralIndex : indexMap.size;

  const parentNode = options.parentNode ?? root;
  const node =
    nodeOrValue && typeof nodeOrValue === "object" && "children" in nodeOrValue
      ? nodeOrValue
      : {{
          value: nodeOrValue,
          next: null,
          children: [],
          sideSlots: new Map(),
          addChild(child) {{
            this.children.push(child);
            return child;
          }},
        }};

  const prevRot = spiralIndex > 0 && indexMap.has(spiralIndex - 1)
    ? indexMap.get(spiralIndex - 1).__spiralRotation
    : null;
  const rot = approximateSpiralRotation(
    spiralIndex,
    Boolean(prevRot && prevRot.flipped),
    options.model ?? REPORT_FORMULA_MODEL
  );

  node.__spiralIndex = spiralIndex;
  node.__spiralRotation = rot;

  if (parentNode && parentNode !== node && typeof parentNode.addChild === "function") {{
    const alreadyChild = Array.isArray(parentNode.children) && parentNode.children.includes(node);
    if (!alreadyChild) parentNode.addChild(node);
  }}

  indexMap.set(spiralIndex, node);
  return node;
}}

/**
 * Retrieves a node by its spiral index (array-style O(1) lookup on a tree).
 */
export function getNodeBySpiralIndex(treeOrRoot, spiralIndex) {{
  const root = treeOrRoot && treeOrRoot.root ? treeOrRoot.root : treeOrRoot;
  const map =
    (treeOrRoot && treeOrRoot.spiralIndexMap instanceof Map && treeOrRoot.spiralIndexMap) ||
    (root && root.__spiralIndexMap instanceof Map && root.__spiralIndexMap);
  return map ? map.get(spiralIndex) ?? null : null;
}}

/**
 * Iterates through nodes in spiral index order (0, 1, 2, ...), optionally
 * wrapping an existing iterator via `makeSpiralIndexIterator`.
 */
export function* iterateTreeBySpiralIndex(treeOrRoot, options = {{}}) {{
  const root = treeOrRoot && treeOrRoot.root ? treeOrRoot.root : treeOrRoot;
  const map =
    (treeOrRoot && treeOrRoot.spiralIndexMap instanceof Map && treeOrRoot.spiralIndexMap) ||
    (root && root.__spiralIndexMap instanceof Map && root.__spiralIndexMap);

  if (!map || map.size === 0) return;

  const sortedIndices = Array.from(map.keys()).sort((a, b) => a - b);
  function* rawOrderedNodes() {{
    for (const k of sortedIndices) {{
      yield map.get(k);
    }}
  }}

  for (const entry of makeSpiralIndexIterator(rawOrderedNodes(), options)) {{
    yield entry.item;
  }}
}}

/**
 * External iterator signature expected by HatNode / Hat / HatTree.
 */
export function* spiralIterator(source, options = {{}}) {{
  if (source && (source.spiralIndexMap instanceof Map || source.root?.__spiralIndexMap instanceof Map)) {{
    yield* iterateTreeBySpiralIndex(source, options);
    return;
  }}

  const collected = [];
  const visited = new Set();
  const visit = (n) => {{
    if (!n || visited.has(n)) return;
    visited.add(n);
    collected.push(n);
    if (Array.isArray(n.children)) {{
      for (const c of n.children) visit(c);
    }}
    if (n.next) visit(n.next);
  }};

  if (source && source.root) visit(source.root);
  else if (source && source.head) visit(source.head);
  else visit(source);

  for (const entry of makeSpiralIndexIterator(collected, options)) {{
    yield entry.item;
  }}
}}

export default spiralIterator;
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Compile MD report formulas into a spiral iterator JS module.")
    parser.add_argument("report_md", type=Path, help="Path to model_report.md")
    parser.add_argument("-o", "--output", type=Path, default=Path("hatSpiralIterator.js"), help="Output JS file")
    args = parser.parse_args()

    parsed = parse_model_report(args.report_md.read_text(encoding="utf-8"))
    js_out = build_spiral_iterator_js(parsed)
    args.output.write_text(js_out, encoding="utf-8")
    print(f"Wrote {args.output} ({len(js_out)} bytes)")


if __name__ == "__main__":
    main()
