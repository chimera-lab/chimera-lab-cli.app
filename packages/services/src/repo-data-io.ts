import { existsSync, mkdirSync } from "node:fs";
import { join } from "node:path";
import { readJsonFile, writeJsonFile } from "./json-io.js";
import { asRecord } from "./type-guards.js";

export interface LocalSyncedCollection<T> {
  local: T[];
  synced: T[];
}

const CHIMERA_LAB_DIR = ".chimera-lab";
const META_FILE = "meta.json";

export function loadMetaCollection(
  repoPath: string,
  section: string
): LocalSyncedCollection<unknown> {
  const metaPath = join(repoPath, CHIMERA_LAB_DIR, META_FILE);
  if (!existsSync(metaPath)) {
    return { local: [], synced: [] };
  }

  const parsed = readJsonFile(metaPath);
  if (!parsed.data || typeof parsed.data !== "object" || Array.isArray(parsed.data)) {
    return { local: [], synced: [] };
  }

  const meta = asRecord(parsed.data);
  if (!meta) {
    return { local: [], synced: [] };
  }
  const repo = asRecord(meta["repo"]);

  const collection = repo ? asRecord(repo[section]) : null;

  const repoValues = collection && Array.isArray(collection["repo"]) ? collection["repo"] : [];
  const syncedValues = collection && Array.isArray(collection["synced"]) ? collection["synced"] : [];

  const local = repoValues;
  const synced = syncedValues;

  return { local, synced };
}

export function saveMetaCollection<T>(
  repoPath: string,
  section: string,
  collection: LocalSyncedCollection<T>
): void {
  const metaDir = join(repoPath, CHIMERA_LAB_DIR);
  mkdirSync(metaDir, { recursive: true });
  const metaPath = join(metaDir, META_FILE);

  const existing = readJsonFile(metaPath).data;
  const existingMeta = asRecord(existing);
  const meta: Record<string, unknown> = existingMeta ? { ...existingMeta } : {};

  const existingRepo = asRecord(meta["repo"]);
  const repo: Record<string, unknown> = existingRepo ? { ...existingRepo } : {};

  const existingSection = asRecord(repo[section]);
  const sectionData: Record<string, unknown> = existingSection ? { ...existingSection } : {};

  sectionData["repo"] = collection.local;
  sectionData["synced"] = collection.synced;
  repo[section] = sectionData;
  meta["repo"] = repo;

  const result = writeJsonFile(metaPath, meta, {
    pretty: true,
    trailingNewline: true,
    atomic: true,
  });

  if (!result.success) {
    throw new Error(result.error?.message ?? `Failed to write ${metaPath}`);
  }
}

export function writeRepoCacheJson(
  repoPath: string,
  fileName: string,
  data: unknown
): string {
  const cacheDir = join(repoPath, CHIMERA_LAB_DIR);
  mkdirSync(cacheDir, { recursive: true });

  const cachePath = join(cacheDir, fileName);
  const result = writeJsonFile(cachePath, data, {
    pretty: true,
    trailingNewline: true,
    atomic: true,
  });

  if (!result.success) {
    throw new Error(result.error?.message ?? `Failed to write ${cachePath}`);
  }

  return cachePath;
}
