/**
 * Line-based unified diff (git style) used to preview template changes.
 */

const DEFAULT_CONTEXT = 3;
/** Above this many line pairs the LCS table is too large; the file is then shown as fully replaced. */
const MAX_LCS_CELLS = 16_000_000;
const BINARY_SNIFF_BYTES = 8000;

type DiffOp = { kind: " " | "-" | "+"; text: string };

function isBinary(content: Buffer): boolean {
  return content.subarray(0, BINARY_SNIFF_BYTES).includes(0);
}

function toLines(content: Buffer): string[] {
  if (content.length === 0) return [];
  const lines = content.toString("utf-8").split("\n");
  if (lines[lines.length - 1] === "") lines.pop();
  return lines;
}

function editScript(a: string[], b: string[]): DiffOp[] {
  const n = a.length;
  const m = b.length;
  if (n * m > MAX_LCS_CELLS) {
    return [
      ...a.map((text): DiffOp => ({ kind: "-", text })),
      ...b.map((text): DiffOp => ({ kind: "+", text })),
    ];
  }

  // Indices are always in range here, so the non-null assertions on array reads are safe.
  const width = m + 1;
  const lcs = new Uint32Array((n + 1) * width);
  for (let i = n - 1; i >= 0; i--) {
    for (let j = m - 1; j >= 0; j--) {
      lcs[i * width + j] =
        a[i]! === b[j]!
          ? lcs[(i + 1) * width + j + 1]! + 1
          : Math.max(lcs[(i + 1) * width + j]!, lcs[i * width + j + 1]!);
    }
  }

  const ops: DiffOp[] = [];
  let i = 0;
  let j = 0;
  while (i < n && j < m) {
    if (a[i] === b[j]) {
      ops.push({ kind: " ", text: a[i]! });
      i++;
      j++;
    } else if (lcs[(i + 1) * width + j]! >= lcs[i * width + j + 1]!) {
      ops.push({ kind: "-", text: a[i]! });
      i++;
    } else {
      ops.push({ kind: "+", text: b[j]! });
      j++;
    }
  }
  for (; i < n; i++) ops.push({ kind: "-", text: a[i]! });
  for (; j < m; j++) ops.push({ kind: "+", text: b[j]! });
  return ops;
}

function formatRange(start: number, count: number): string {
  return count === 1 ? `${start}` : `${start},${count}`;
}

/**
 * Unified diff between two versions of a file. `null` means the file does not exist on that side.
 * Returns an empty string when the contents are identical.
 */
export function unifiedDiff(
  file: string,
  before: Buffer | null,
  after: Buffer | null,
  context = DEFAULT_CONTEXT
): string {
  const beforeBytes = before ?? Buffer.alloc(0);
  const afterBytes = after ?? Buffer.alloc(0);
  if (beforeBytes.equals(afterBytes)) return "";

  const beforeLabel = before ? `a/${file}` : "/dev/null";
  const afterLabel = after ? `b/${file}` : "/dev/null";
  if (isBinary(beforeBytes) || isBinary(afterBytes)) {
    return `Binary files ${beforeLabel} and ${afterLabel} differ\n`;
  }

  const ops = editScript(toLines(beforeBytes), toLines(afterBytes));

  // Group changed operations into hunks, merging hunks whose context overlaps or touches.
  const ranges: Array<{ start: number; end: number }> = [];
  ops.forEach((op, idx) => {
    if (op.kind === " ") return;
    const start = Math.max(0, idx - context);
    const end = Math.min(ops.length - 1, idx + context);
    const last = ranges[ranges.length - 1];
    if (last && start <= last.end + 1) {
      last.end = Math.max(last.end, end);
    } else {
      ranges.push({ start, end });
    }
  });
  if (ranges.length === 0) return "";

  const out = [`--- ${beforeLabel}`, `+++ ${afterLabel}`];
  let cursor = 0;
  let oldPos = 0;
  let newPos = 0;
  const advanceTo = (target: number): void => {
    for (; cursor < target; cursor++) {
      const op = ops[cursor]!;
      if (op.kind !== "+") oldPos++;
      if (op.kind !== "-") newPos++;
    }
  };

  for (const range of ranges) {
    advanceTo(range.start);
    const body = ops.slice(range.start, range.end + 1);
    const oldCount = body.filter((op) => op.kind !== "+").length;
    const newCount = body.filter((op) => op.kind !== "-").length;
    // Empty side: git reports the line before the hunk, so the start is not shifted by one.
    const oldStart = oldCount === 0 ? oldPos : oldPos + 1;
    const newStart = newCount === 0 ? newPos : newPos + 1;
    out.push(`@@ -${formatRange(oldStart, oldCount)} +${formatRange(newStart, newCount)} @@`);
    for (const op of body) out.push(`${op.kind}${op.text}`);
    advanceTo(range.end + 1);
  }

  return `${out.join("\n")}\n`;
}
