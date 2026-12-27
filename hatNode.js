/**
 * Hat Library
 * A node-based linked-list & tree-capable "Hat" data structure that delegates
 * traversal/indexing to an external spiral iterator function.
 */

/**
 * Default placeholder for an external spiral iterator.
 * Intentionally blank/no-op by default: this structure is designed for a
 * spiral iterator supplied from an outside source.
 *
 * Expected external spiral iterator signature:
 *   spiralIterator(rootOrHat, options) -> iterable or generator yielding nodes/values
 */
// const defaultSpiralIterator = function* (_source, _options = {}) {
//   // Intentionally blank: supply an external spiral iterator function
// };

/**
 * Represents a single node in a Hat linked list / HatTree.
 * Tracks per-side slot counts derived from valid adjacent hat-side connections
 * in a properly configured hat pattern.
 */
export class HatNode {
  /**
   * @param {*} value - Data stored in this hat node
   * @param {Object} [options]
   * @param {HatNode|null} [options.next=null] - Next node in the linked list
   * @param {HatNode[]} [options.children=[]] - Child nodes when used in a HatTree
   * @param {Record<string, number>|Map<string, number>} [options.sideSlots] -
   *   Actual slot counts per hat side for a properly set-up hat pattern
   */
  constructor(value, { next = null, children = [], sideSlots = {} } = {}) {
    this.value = value;
    this.next = next;
    this.children = Array.isArray(children) ? [...children] : [];

    // Stores the actual slot count per side (not ill-fitting speculative capacity,
    // but valid slots formed by connected adjacent hat sides in a proper pattern).
    this.sideSlots = new Map();
    this.setSideSlots(sideSlots);

    // Optional per-node external spiral iterator override
    this.externalIterator = null;
  }

  /**
   * Sets or replaces the slot counts for each side on this node.
   * @param {Record<string, number>|Map<string, number>|Array<[string, number]>} entries
   */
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

  /**
   * Sets the slot count for a specific hat side.
   * @param {string} side
   * @param {number} count
   */
  setSideSlotCount(side, count) {
    if (typeof side !== "string" || side.trim() === "") {
      throw new TypeError("Hat side identifier must be a non-empty string.");
    }
    if (!Number.isInteger(count) || count < 0) {
      throw new RangeError(`Slot count for side "${side}" must be a non-negative integer.`);
    }
    this.sideSlots.set(side, count);
  }

  /**
   * Registers a valid slot connection between two adjacent hat sides,
   * incrementing the slot count on both sides for a properly aligned pattern.
   * @param {string} sideA
   * @param {string} sideB
   * @param {number} [slotsAdded=1]
   */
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

  /**
   * Returns how many slots a given side actually contains.
   * @param {string} side
   * @returns {number}
   */
  getSideSlotCount(side) {
    return this.sideSlots.get(side) ?? 0;
  }

  /**
   * Returns total slots across all sides on this node.
   * @returns {number}
   */
  getTotalSlots() {
    let total = 0;
    for (const count of this.sideSlots.values()) {
      total += count;
    }
    return total;
  }

  /**
   * Attaches a child HatNode for tree usage.
   * @param {HatNode} childNode
   * @returns {HatNode}
   */
  addChild(childNode) {
    if (!(childNode instanceof HatNode)) {
      throw new TypeError("Child must be an instance of HatNode.");
    }
    this.children.push(childNode);
    return childNode;
  }

  /**
   * Attaches an outside spiral iterator function to this node.
   * @param {Function|null} iteratorFn
   */
  setExternalIterator(iteratorFn) {
    if (iteratorFn !== null && typeof iteratorFn !== "function") {
      throw new TypeError("External spiral iterator must be a function or null.");
    }
    this.externalIterator = iteratorFn;
  }

  /**
   * Iterates starting from this node using an external spiral iterator.
   * @param {Function} [spiralIteratorFn=this.externalIterator]
   * @param {Object} [options]
   */
  *[Symbol.iterator]() {
    yield* this.iterateWith(this.externalIterator);
  }

  /**
   * Executes an external spiral iterator against this node.
   * @param {Function|null} spiralIteratorFn
   * @param {Object} [options]
   */
  *iterateWith(spiralIteratorFn, options = {}) {
    const fn = spiralIteratorFn ?? this.externalIterator;

    // Default iterator function is intentionally blank/commented out:
    // expects an outside spiral iterator function to be provided.
    if (typeof fn !== "function") {
      return;
    }

    const stream = fn(this, options);
    if (stream && typeof stream[Symbol.iterator] === "function") {
      for (const item of stream) {
        yield item;
      }
    }
  }
}

/**
 * Linked-list Hat structure whose elements are HatNodes with per-side slot counts,
 * navigated via an external spiral iterator rather than numeric array indexing.
 */
export class Hat {
  /**
   * @param {Object} [options]
   * @param {Function|null} [options.spiralIterator=null] - Outside spiral iterator function
   */
  constructor({ spiralIterator = null } = {}) {
    this.head = null;
    this.tail = null;
    this.length = 0;
    this.spiralIterator = null;

    if (spiralIterator !== null) {
      this.setSpiralIterator(spiralIterator);
    }
  }

  /**
   * Configures the external spiral iterator used to traverse this Hat.
   * @param {Function} spiralIteratorFn
   */
  setSpiralIterator(spiralIteratorFn) {
    if (typeof spiralIteratorFn !== "function") {
      throw new TypeError("spiralIterator must be a function.");
    }
    this.spiralIterator = spiralIteratorFn;
  }

  /**
   * Appends a new HatNode (or wraps a raw value in a HatNode) to the linked list.
   * @param {HatNode|*} nodeOrValue
   * @param {Object} [nodeOptions]
   * @returns {HatNode}
   */
  append(nodeOrValue, nodeOptions = {}) {
    const node =
      nodeOrValue instanceof HatNode
        ? nodeOrValue
        : new HatNode(nodeOrValue, nodeOptions);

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

  /**
   * Prepends a new HatNode to the front of the hat linked list.
   * @param {HatNode|*} nodeOrValue
   * @param {Object} [nodeOptions]
   * @returns {HatNode}
   */
  prepend(nodeOrValue, nodeOptions = {}) {
    const node =
      nodeOrValue instanceof HatNode
        ? nodeOrValue
        : new HatNode(nodeOrValue, nodeOptions);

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

  /**
   * Aggregates actual slot counts per side across every HatNode in the linked list.
   * @returns {Record<string, number>}
   */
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

  /**
   * Returns total slots across all sides and all nodes in this Hat.
   * @returns {number}
   */
  getTotalPatternSlots() {
    const summary = this.getSlotSummaryBySide();
    return Object.values(summary).reduce((acc, n) => acc + n, 0);
  }

  /**
   * Traverses the Hat using the external spiral iterator (or a one-off override).
   * @param {Function|null} [overrideIterator=null]
   * @param {Object} [options={}]
   */
  *spiralTraverse(overrideIterator = null, options = {}) {
    const iteratorFn = overrideIterator ?? this.spiralIterator;

    // Default function is intentionally blank:
    // this Hat class is built around an outside spiral iterator.
    if (typeof iteratorFn !== "function") {
      return;
    }

    const result = iteratorFn(this, options);
    if (result && typeof result[Symbol.iterator] === "function") {
      for (const item of result) {
        yield item;
      }
    }
  }

  /**
   * Makes `for...of` and spread syntax use the external spiral iterator.
   */
  *[Symbol.iterator]() {
    yield* this.spiralTraverse();
  }
}

/**
 * Large tree structure composed of HatNodes / Hats, allowing hierarchical
 * branching while using an external spiral iterator for non-indexed navigation.
 */
export class HatTree {
  /**
   * @param {HatNode} rootNode
   * @param {Function|null} [spiralIterator=null]
   */
  constructor(rootNode, spiralIterator = null) {
    if (!(rootNode instanceof HatNode)) {
      throw new TypeError("HatTree root must be a HatNode.");
    }
    this.root = rootNode;
    this.spiralIterator = null;
    if (spiralIterator !== null) {
      this.setSpiralIterator(spiralIterator);
    }
  }

  setSpiralIterator(spiralIteratorFn) {
    if (typeof spiralIteratorFn !== "function") {
      throw new TypeError("spiralIterator must be a function.");
    }
    this.spiralIterator = spiralIteratorFn;
  }

  *spiralTraverse(overrideIterator = null, options = {}) {
    const iteratorFn = overrideIterator ?? this.spiralIterator;
    if (typeof iteratorFn !== "function") {
      return;
    }

    const stream = iteratorFn(this, options);
    if (stream && typeof stream[Symbol.iterator] === "function") {
      for (const item of stream) {
        yield item;
      }
    }
  }

  *[Symbol.iterator]() {
    yield* this.spiralTraverse();
  }
}
