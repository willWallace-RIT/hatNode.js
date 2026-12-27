# Hat Node & Spiral Iterator (`hatNode.js` + `hatSpiralIterator.js`)

A dual-navigation data structure and external spiral-iterator pipeline designed around the **HatNode** class so a single collection of hat nodes can be navigated as a **tree**, a **linked list**, and a **spiral-indexed array** simultaneously—while pairing with the **Hat Orbit** trainer and your open-source GitHub repository [[https://github.com/willWallace-RIT/hat-Agent-Trainer](https://github.com/willWallace-RIT/hat-Agent-Trainer)]

---

## Overview

`hatNode.js` is built as a structural wrapper around hat nodes so you aren't locked into a single traversal model:

* **Tree Structure (`HatNode.children`, `HatTree`)**: Hierarchical parent/child branching for nested hat clusters and subtrees.
* **Linked List Structure (`HatNode.next`, `Hat`)**: Sequential node chaining with `append`, `prepend`, and per-side slot accounting (`sideSlots`, `connectAdjacentSides`, `getSlotSummaryBySide`).
* **Array-Like Spiral Index Access (`spiralIndexMap`, `addSpiralNode`, `atSpiralIndex`, `iterateSpiralIndices`)**: Assigns and tracks spiral indices alongside tree/list links so nodes can be looked up or stepped through by spiral index without losing their hierarchical relationships.
* **External Spiral Iterator (`hatSpiralIterator.js` & `md_to_spiral_iterator.py`)**: Keeps the core `HatNode` / `Hat` / `HatTree` classes free of embedded iterator logic, optionally loading `spiralIterator` from `./hatSpiralIterator.js` when present or accepting any custom iterator/generator passed in at runtime.

---

## Pairing with Hat Orbit Trainer & GitHub

This structure is designed to work alongside the **Hat agent** trainer pipeline and an open-source repositories on GitHub:

* **GitHub Profile**:[[https://github.com/willWallace-RIT/hat-Agent-Trainer](https://github.com/willWallace-RIT/hat-Agent-Trainer)]
* **Workflow**:
  1. Run the Hat Orbit trainer to produce a training report (`model_report.md`) containing the learned utility weights, radius/area growth formulas, seam rules, and chirality transition probabilities.
  2. Run `md_to_spiral_iterator.py` on the report to generate `hatSpiralIterator.js` with the formula-driven spiral rotation approximator (`approximateSpiralRotation`), iterator-to-iterator wrapper (`makeSpiralIndexIterator`), and spiral index helpers.
  3. Attach or optionally load `hatSpiralIterator.js` in `hatNode.js` via `useOptionalSpiralFile("./hatSpiralIterator.js")` or `setSpiralIterator(...)` / `setExternalIterator(...)`.

---

## Quick Start

```javascript
import { Hat, HatNode, HatTree, loadOptionalSpiralIterator } from "./hatNode.js";

// 1. Tree + Spiral Index navigation
const tree = new HatTree(new HatNode("Root"));
await tree.useOptionalSpiralFile("./hatSpiralIterator.js");

const branchA = tree.addSpiralNode("Hat-A", { parentNode: tree.root });
const leafB = tree.addSpiralNode("Hat-B", { parentNode: branchA });

// Navigate as a tree
console.log(tree.root.children[0] === branchA); // true
console.log(branchA.children[0] === leafB);    // true

// Navigate by spiral index (array-like lookup & ordered iteration)
console.log(tree.atSpiralIndex(1)?.value); // "Hat-A"
for (const node of tree.iterateSpiralIndices()) {
  console.log(node.__spiralIndex, node.value, node.__spiralRotation);
}

// 2. Linked-list Hat structure
const list = new Hat();
const externalFn = await loadOptionalSpiralIterator("./hatSpiralIterator.js");
if (externalFn) list.setSpiralIterator(externalFn);

const n1 = list.append("First", { sideSlots: { S0: 1 } });
const n2 = list.append("Second");
n1.connectAdjacentSides("S0", "S1", 1);

for (const node of list) {
  console.log(node.value, n2.next);
}
```
