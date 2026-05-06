export type OpenClosedState = "open" | "closed";

export function parseOpenClosedStateOption(
  value: string
): OpenClosedState | undefined {
  if (value === "all") return undefined;
  if (value === "open" || value === "closed") return value;
  return undefined;
}
