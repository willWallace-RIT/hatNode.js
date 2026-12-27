import { Hat, HatNode, HatTree } from "./hat.js";

// External spiral iterator function supplied from outside the Hat classes.
// Walks a Hat linked list or HatTree in a spiral/alternating outward-inward node order
// without relying on direct array indexing.
function* externalSpiralIterator(structure) {
  const collected = [];

  if (structure instanceof Hat) {
    let curr = structure.head;
    while (curr) {
      collected.push(curr);
      curr = curr.next;
    }
  } else if (structure instanceof HatTree) {
    const queue = [structure.root];
    while (queue.length > 0) {
      const node = queue.shift();
      collected.push(node);
      for (const child of node.children) {
        queue.push(child);
      }
    }
  } else if (structure instanceof HatNode) {
    let curr = structure;
    while (curr) {
      collected.push(curr);
      curr = curr.next;
    }
  }

  // Spiral-style step order: start near center, expand outward left/right
  if (collected.length === 0) return;
  let left = Math.floor((collected.length - 1) / 2);
  let right = left + 1;
  let step = 0;

  while (left >= 0 || right < collected.length) {
    if (step % 2 === 0 && left >= 0) {
      yield collected[left--];
    } else if (right < collected.length) {
      yield collected[right++];
    } else if (left >= 0) {
      yield collected[left--];
    }
    step += 1;
  }
}

// 1. Build a Hat linked list with connected adjacent hat sides (slots)
const crown = new HatNode("Crown");
crown.connectAdjacentSides("left", "front", 2);
crown.connectAdjacentSides("front", "right", 1);

const brim = new HatNode("Brim");
brim.connectAdjacentSides("left", "back", 3);
brim.connectAdjacentSides("right", "back", 2);

const band = new HatNode("Band");
band.connectAdjacentSides("front", "right", 2);

const hatList = new Hat({ spiralIterator: externalSpiralIterator });
hatList.append(crown);
hatList.append(brim);
hatList.append(band);

console.log("Slots per side across Hat:", hatList.getSlotSummaryBySide());
console.log("Spiral traversal of Hat linked list:");
for (const node of hatList) {
  console.log(`- ${node.value} (total slots: ${node.getTotalSlots()})`);
}

// 2. Treat HatNodes as a larger HatTree
const branchLeft = new HatNode("Panel-A");
branchLeft.connectAdjacentSides("left", "front", 1);
crown.addChild(branchLeft);
crown.addChild(band);

const hatTree = new HatTree(crown, externalSpiralIterator);
console.log("Spiral traversal of HatTree:");
for (const node of hatTree) {
  console.log(`- Tree node: ${node.value}`);
}
