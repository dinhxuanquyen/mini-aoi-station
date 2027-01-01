/**
 * Cắt đoạn gốc thành các phần để tô những câu đã được trích: [{ text, cited }].
 * Trích dẫn có thể khác chữ hoa và chỗ xuống dòng, giống cách máy chủ đối chiếu.
 */
export function markQuotes(text, quotes) {
  const ranges = quotes
    .map((quote) => {
      const pattern = quote.trim().split(/\s+/).map(escape).join("\\s+");
      const found = pattern && new RegExp(pattern, "iu").exec(text);
      return found && [found.index, found.index + found[0].length];
    })
    .filter(Boolean)
    .sort((a, b) => a[0] - b[0]);

  const parts = [];
  let position = 0;
  for (const [start, end] of ranges) {
    if (end <= position) continue;
    const from = Math.max(start, position); // hai trích dẫn chồng lên nhau
    if (from > position) parts.push({ text: text.slice(position, from), cited: false });
    parts.push({ text: text.slice(from, end), cited: true });
    position = end;
  }
  if (position < text.length) parts.push({ text: text.slice(position), cited: false });
  return parts;
}

const escape = (word) => word.replace(/[.*+?^${}()|[\]\\/]/g, "\\$&");

/** Gom mục lục theo quy trình: [{ code, title, sections }]. */
export function groupByProcedure(passages) {
  const groups = new Map();
  for (const p of passages) {
    const code = p.id.split("#")[0];
    if (!groups.has(code)) groups.set(code, { code, title: p.title, sections: [] });
    groups.get(code).sections.push(p);
  }
  return [...groups.values()];
}
