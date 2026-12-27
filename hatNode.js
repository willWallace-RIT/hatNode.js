/**
 * Hat Library (`hatNode.js`)
 * Node-based linked-list & tree structure supporting both hierarchical tree
 * navigation (`children` / `next`) and spiral-index array-like access, while
 * optionally pulling external spiral iterator functions from `hatSpiralIterator.js`.
 */

// Optional external spiral iterator hook (populated when `./hatSpiralIterator.js` is loaded)
// const defaultSpiralIterator = function* (_source, _options = {}) {};

export async function loadOptionalSpiralModule(modulePath = "./hatSpiralIterator.js") {
  try {
    return await import(modulePath);
  } catch (_err) {
    return null;
  }
}

export async function loadOptionalSpiralIterator(modulePath = "./hatSpiralIterator.js") {
  const mod = await loadOptionalSpiralModule(modulePath);
  if (!mod) return null;
  if (typeof mod.spiralIterator === "function") return mod.spiralIterator;
  if (typeof mod.default === "function") return mod.default;
  return null;
}

export class HatNode {
  constructor(value, { next = null, children = [], sideSlots = {}, spiralIndex = null } = {}) {
    this.value = value;
    this.next = next;
    this.children = Array.isArray(children) ? [...children] : [];
    this.sideSlots = new Map();
    this.setSideSlots(sideSlots);
    this.externalIterator = null;
    this.__spiralIndex = spiralIndex;
    this.__spiralRotation = null;
  }

  setSideSlots(entries) {
    this.sideSlots.clear();
    if (!entries) return;
    const pairs =
      entries instanceof Map
        ? Array.from(entries.entries())
        : Array.isArray(entries)
          ? entries
          : Object.entries(entries);
    for (const [side, count] of pairs) {
      this.setSideSlotCount(side, count);
    }
  }

  setSideSlotCount(side, count) {
    if (typeof side !== "string" || side.trim() === "") {
      throw new TypeError("Hat side identifier must be a non-empty string.");
    }
    if (!Number.isInteger(count) || count < 0) {
      throw new RangeError(`Slot count for side "${side}" must be a non-negative integer.`);
    }
    this.sideSlots.set(side, count);
  }

  connectAdjacentSides(sideA, sideB, slotsAdded = 1) {
    if (sideA === sideB) {
      throw new Error("A slot connection must link two adjacent distinct hat sides.");
    }
    if (!Number.isInteger(slotsAdded) || slotsAdded <= 0) {
      throw new RangeError("slotsAdded must be a positive integer.");
    }
    const currentA = this.sideSlots.get(sideA) ?? 0;
    const currentB = this.sideSlots.get(sideB) ?? 0;
    this.sideSlots.set(sideA, currentA + slotsAdded);
    this.sideSlots.set(sideB, currentB + slotsAdded);
  }

  getSideSlotCount(side) {
    return this.sideSlots.get(side) ?? 0;
  }

  getTotalSlots() {
    let total = 0;
    for (const count of this.sideSlots.values()) total += count;
    return total;
  }

  addChild(childNode) {
    if (!(childNode instanceof HatNode)) {
      throw new TypeError("Child must be an instance of HatNode.");
    }
    this.children.push(childNode);
    return childNode;
  }

  setExternalIterator(iteratorFn) {
    if (iteratorFn !== null && typeof iteratorFn !== "function") {
      throw new TypeError("External spiral iterator must be a function or null.");
    }
    this.externalIterator = iteratorFn;
  }

  async useOptionalSpiralFile(modulePath = "./hatSpiralIterator.js") {
    const fn = await loadOptionalSpiralIterator(modulePath);
    if (fn) this.setExternalIterator(fn);
    return fn;
  }

  *[Symbol.iterator]() {
    yield* this.iterateWith(this.externalIterator);
  }

  *iterateWith(spiralIteratorFn, options = {}) {
    const fn = spiralIteratorFn ?? this.externalIterator;
    if (typeof fn !== "function") return;
    const stream = fn(this, options);
    if (stream && typeof stream[Symbol.iterator] === "function") {
      for (const item of stream) yield item;
    }
  }
}

export class Hat {
  constructor({ spiralIterator = null } = {}) {
    this.head = null;
    this.tail = null;
    this.length = 0;
    this.spiralIterator = null;
    if (spiralIterator !== null) this.setSpiralIterator(spiralIterator);
  }

  setSpiralIterator(spiralIteratorFn) {
    if (typeof spiralIteratorFn !== "function") {
      throw new TypeError("spiralIterator must be a function.");
    }
    this.spiralIterator = spiralIteratorFn;
  }

  async useOptionalSpiralFile(modulePath = "./hatSpiralIterator.js") {
    const fn = await loadOptionalSpiralIterator(modulePath);
    if (fn) this.setSpiralIterator(fn);
    return fn;
  }

  append(nodeOrValue, nodeOptions = {}) {
    const node = nodeOrValue instanceof HatNode ? nodeOrValue : new HatNode(nodeOrValue, nodeOptions);
    if (!this.head) {
      this.head = node;
      this.tail = node;
    } else {
      this.tail.next = node;
      this.tail = node;
    }
    this.length += 1;
    return node;
  }

  prepend(nodeOrValue, nodeOptions = {}) {
    const node = nodeOrValue instanceof HatNode ? nodeOrValue : new HatNode(nodeOrValue, nodeOptions);
    if (!this.head) {
      this.head = node;
      this.tail = node;
    } else {
      node.next = this.head;
      this.head = node;
    }
    this.length += 1;
    return node;
  }

  getSlotSummaryBySide() {
    const summary = {};
    let current = this.head;
    while (current) {
      for (const [side, count] of current.sideSlots.entries()) {
        summary[side] = (summary[side] ?? 0) + count;
      }
      current = current.next;
    }
    return summary;
  }

  getTotalPatternSlots() {
    return Object.values(this.getSlotSummaryBySide()).reduce((acc, n) => acc + n, 0);
  }

  *spiralTraverse(overrideIterator = null, options = {}) {
    const iteratorFn = overrideIterator ?? this.spiralIterator;
    if (typeof iteratorFn !== "function") return;
    const result = iteratorFn(this, options);
    if (result && typeof result[Symbol.iterator] === "function") {
      for (const item of result) yield item;
    }
  }

  *[Symbol.iterator]() {
    yield* this.spiralTraverse();
  }
}

export class HatTree {
  constructor(rootNode, spiralIterator = null) {
    if (!(rootNode instanceof HatNode)) {
      throw new TypeError("HatTree root must be a HatNode.");
    }
    this.root = rootNode;
    this.spiralIterator = null;
    this.spiralIndexMap = new Map();
    this.root.__spiralIndexMap = this.spiralIndexMap;
    if (this.root.__spiralIndex === null) {
      this.root.__spiralIndex = 0;
    }
    this.spiralIndexMap.set(this.root.__spiralIndex, this.root);
    if (spiralIterator !== null) this.setSpiralIterator(spiralIterator);
  }

  setSpiralIterator(spiralIteratorFn) {
    if (typeof spiralIteratorFn !== "function") {
      throw new TypeError("spiralIterator must be a function.");
    }
    this.spiralIterator = spiralIteratorFn;
  }

  async useOptionalSpiralFile(modulePath = "./hatSpiralIterator.js") {
    const mod = await loadOptionalSpiralModule(modulePath);
    if (mod && typeof mod.spiralIterator === "function") {
      this.setSpiralIterator(mod.spiralIterator);
      this._externalMod = mod;
      return mod.spiralIterator;
    }
    return null;
  }

  /**
   * Adds a HatNode into the tree while registering its spiral index for
   * array-like indexed access (`atSpiralIndex(idx)`).
   */
  addSpiralNode(nodeOrValue, { parentNode = this.root, spiralIndex = null, sideSlots = {} } = {}) {
    const idx = spiralIndex !== null ? spiralIndex : this.spiralIndexMap.size;
    const node =
      nodeOrValue instanceof HatNode
        ? nodeOrValue
        : new HatNode(nodeOrValue, { sideSlots, spiralIndex: idx });
    node.__spiralIndex = idx;

    if (this._externalMod && typeof this._externalMod.addToHatTreeBySpiralIndex === "function") {
      this._externalMod.addToHatTreeBySpiralIndex(this, node, { parentNode, spiralIndex: idx });
    } else {
      if (parentNode && parentNode !== node && typeof parentNode.addChild === "function") {
        if (!parentNode.children.includes(node)) parentNode.addChild(node);
      }
      this.spiralIndexMap.set(idx, node);
    }
    return node;
  }

  atSpiralIndex(index) {
    return this.spiralIndexMap.get(index) ?? null;
  }

  *iterateSpiralIndices(options = {}) {
    if (this._externalMod && typeof this._externalMod.iterateTreeBySpiralIndex === "function") {
      yield* this._externalMod.iterateTreeBySpiralIndex(this, options);
      return;
    }
    const keys = Array.from(this.spiralIndexMap.keys()).sort((a, b) => a - b);
    for (const k of keys) {
      yield this.spiralIndexMap.get(k);
    }
  }

  *spiralTraverse(overrideIterator = null, options = {}) {
    const iteratorFn = overrideIterator ?? this.spiralIterator;
    if (typeof iteratorFn !== "function") return;
    const stream = iteratorFn(this, options);
    if (stream && typeof stream[Symbol.iterator] === "function") {
      for (const item of stream) yield item;
    }
  }

  *[Symbol.iterator]() {
    yield* this.spiralTraverse();
  }
}
