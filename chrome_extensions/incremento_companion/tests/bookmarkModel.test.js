import test from "node:test";
import assert from "node:assert/strict";

import {
  DEFAULT_PRIORITY,
  bookmarkImportItem,
  buildBookmarkItems,
  buildBookmarkTreeIndex,
  bookmarkSelectionPrefix,
  collectBookmarkIds,
  countSelected,
  findNodeById,
  formatPriority,
  getSelectedItems,
  parseTags,
  parsePriorityText,
  priorityToSliderValue,
  setSelectedForIds,
  sliderValueToPriority,
  updateBookmarkItem,
} from "../src/bookmarks/bookmarkModel.js";

test("folder ranges and selection prefixes keep nested totals with linear storage", () => {
  const tree = makeTree();
  const items = buildBookmarkItems(tree);
  const index = buildBookmarkTreeIndex(tree);
  const prefix = bookmarkSelectionPrefix(index, setSelectedForIds(items, ["11", "21"], true));
  const [start, end] = index.ranges.get("10");
  assert.deepEqual(index.bookmarkIds.slice(start, end), ["11", "12"]);
  assert.equal(prefix[end] - prefix[start], 1);
  assert.equal(index.nodes.get("12").title, "Spec PDF");
  let deep = {id: "leaf", url: "https://example.test"};
  for (let i = 0; i < 10000; i++) deep = {id: String(i), children: [deep]};
  const large = buildBookmarkTreeIndex([deep]);
  assert.equal(large.ranges.size, 10001);
  assert.deepEqual(large.bookmarkIds, ["leaf"]);
});

test("building bookmark metadata handles deep folders without recursive copies", () => {
  let node = {id: "deep-leaf", title: "Leaf", url: "https://example.test"};
  for (let i = 4999; i >= 0; i--) node = {id: `folder-${i}`, title: `Folder ${i}`, children: [node]};
  const items = buildBookmarkItems([node]);
  assert.equal(Object.keys(items).length, 1);
  assert.ok(items['deep-leaf'].folderPath.startsWith('Folder 0 / Folder 1'));
  assert.ok(items['deep-leaf'].folderPath.endsWith('Folder 4999'));
});

function makeTree() {
  return [
    {
      id: "0",
      title: "",
      children: [
        {
          id: "10",
          title: "Programming",
          children: [
            {
              id: "11",
              title: "JS Video",
              url: "https://www.youtube.com/watch?v=abc123",
            },
            {
              id: "12",
              title: "Spec PDF",
              url: "https://example.com/spec.pdf",
            },
          ],
        },
        {
          id: "20",
          title: "Reference",
          children: [
            {
              id: "21",
              title: "Article",
              url: "https://example.com/article",
            },
          ],
        },
      ],
    },
  ];
}

test("buildBookmarkItems indexes bookmarks with folder path and detected kind", () => {
  const items = buildBookmarkItems(makeTree());

  assert.equal(Object.keys(items).length, 3);
  assert.deepEqual(items["11"], {
    id: "11",
    title: "JS Video",
    url: "https://www.youtube.com/watch?v=abc123",
    folderPath: "Programming",
    kind: "video",
    tagsText: "",
    priority: DEFAULT_PRIORITY,
    priorityText: "50.0000",
    selected: false,
    importState: "",
    importError: "",
  });
  assert.equal(items["12"].kind, "pdf");
  assert.equal(items["21"].kind, "webpage");
  assert.equal(items["21"].folderPath, "Reference");
});

test("building opaque bookmark IDs preserves supplied state and first occurrence", () => {
  const existingItem = Object.freeze({ id: "saved", title: "Keep edits", selected: true });
  const initial = Object.freeze({ saved: existingItem });
  const children = Array.from({length: 32}, (_, index) => Object.freeze({
    id: `opaque_${index}`, title: `Bookmark ${index}`, url: `https://example.com/${index}`,
  }));
  const nodes = Object.freeze([Object.freeze({
    id: "folder", title: "Research", children: Object.freeze([
      ...children, Object.freeze({id: "opaque_0", title: "Duplicate", url: "https://example.com/other"}),
      Object.freeze({id: "saved", title: "Overwrite", url: "https://example.com/saved"}),
    ]),
  })]);

  const result = buildBookmarkItems(nodes, ["Parent"], initial);

  assert.equal(Object.keys(result).length, 33);
  assert.deepEqual(Object.keys(initial), ["saved"]);
  assert.equal(result.saved, existingItem);
  assert.equal(result.opaque_0.title, "Bookmark 0");
  assert.equal(result.opaque_31.folderPath, "Parent / Research");
  assert.equal(result.opaque_31.selected, false);
  assert.equal(buildBookmarkItems([], [], initial), initial);
  assert.equal(buildBookmarkItems([{id: "saved", url: "https://example.com"}], [], initial), initial);
});

test("building from a null-prototype seed keeps computed bookmark keys as own properties", () => {
  const initial = Object.create(null);
  const result = buildBookmarkItems([{id: "__proto__", title: "Own item", url: "https://example.com"}], [], initial);

  assert.equal(Object.hasOwn(result, "__proto__"), true);
  assert.equal(result.__proto__.title, "Own item");
  assert.equal(Object.getPrototypeOf(result), Object.prototype);
  assert.deepEqual(Object.keys(initial), []);
});

test("collectBookmarkIds returns nested bookmark ids that exist in the index", () => {
  const tree = makeTree();
  const items = buildBookmarkItems(tree);

  assert.deepEqual(collectBookmarkIds(tree[0].children[0], items), ["11", "12"]);
  assert.deepEqual(collectBookmarkIds(tree[0].children[1], items), ["21"]);
});

test("findNodeById finds nested folders and bookmarks", () => {
  const tree = makeTree();

  assert.equal(findNodeById(tree, "10")?.title, "Programming");
  assert.equal(findNodeById(tree, "12")?.title, "Spec PDF");
  assert.equal(findNodeById(tree, "999"), null);
});

test("setSelectedForIds updates only the requested bookmark ids", () => {
  const initial = buildBookmarkItems(makeTree());
  const updated = setSelectedForIds(initial, ["11", "21"], true);

  assert.equal(updated["11"].selected, true);
  assert.equal(updated["21"].selected, true);
  assert.equal(updated["12"].selected, false);
  assert.equal(initial["11"].selected, false);
});

test("countSelected and getSelectedItems reflect selected bookmarks", () => {
  const items = setSelectedForIds(buildBookmarkItems(makeTree()), ["11", "12"], true);

  assert.equal(countSelected(["11", "12", "21"], items), 2);
  assert.deepEqual(
    getSelectedItems(items).map((item) => item.id).sort(),
    ["11", "12"]
  );
});

test("updateBookmarkItem applies targeted updates", () => {
  const items = buildBookmarkItems(makeTree());
  const updated = updateBookmarkItem(items, "12", {
    title: "Updated PDF",
    tagsText: "anki pdf",
  });

  assert.equal(updated["12"].title, "Updated PDF");
  assert.equal(updated["12"].tagsText, "anki pdf");
  assert.equal(items["12"].title, "Spec PDF");
});

test("import snapshots use the active unblurred title and preserve every other import field", () => {
  const item = {...buildBookmarkItems(makeTree())["12"], priority: 17.1234, tagsText: "math, notes"};
  const expected = {id: "12", url: item.url, kind: "pdf", priority: 17.1234, tags: ["math", "notes"]};
  for (const [draft, title] of [
    [{id: "12", value: "  Zebra notes  "}, "Zebra notes"],
    [{id: "12", value: " "}, "Untitled bookmark"],
    [{id: "21", value: "Other title"}, item.title],
    [null, item.title],
  ]) {
    assert.deepEqual(bookmarkImportItem(item, draft), {...expected, title});
  }
});

test("the selected import list follows the chosen locale's collation", () => {
  const nodes = ["čaj", "cesta", "ćuk"].map(title => ({id: title, title, url: "https://example.test"}));
  const items = setSelectedForIds(buildBookmarkItems(nodes), nodes.map(node => node.id), true);
  assert.deepEqual(getSelectedItems(items, "hr").map(item => item.title), ["cesta", "čaj", "ćuk"]);
  assert.deepEqual(getSelectedItems(items, "en").map(item => item.title), ["čaj", "cesta", "ćuk"]);
});

test("parseTags normalizes whitespace, commas, and duplicates", () => {
  assert.deepEqual(parseTags("anki, pdf  browser   anki"), ["anki", "pdf", "browser"]);
  assert.deepEqual(parseTags(""), []);
});

test("priority helpers preserve four-decimal priority values", () => {
  assert.equal(formatPriority(50), "50.0000");
  assert.equal(parsePriorityText("12.34567"), null);
  assert.equal(parsePriorityText("12.3456"), 12.3456);
  assert.equal(parsePriorityText(""), DEFAULT_PRIORITY);
});

test("priority slider mapping matches a linear 0-100 priority scale", () => {
  assert.equal(sliderValueToPriority(0), 0);
  assert.equal(sliderValueToPriority(5000), 50);
  assert.equal(sliderValueToPriority(10000), 100);
  assert.equal(priorityToSliderValue(0), 0);
  assert.equal(priorityToSliderValue(50), 5000);
  assert.equal(priorityToSliderValue(100), 10000);
});
