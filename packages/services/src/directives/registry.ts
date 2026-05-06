import type { CmrDirective } from "@chimera-lab/core";
import type { CmrResolveResult } from "../cmr-directive-resolver.js";

export type DirectiveHandler = (
  params: Record<string, string>
) => Promise<CmrResolveResult>;

export interface RegisteredDirective {
  group: string;
  subcommand: string;
  handler: DirectiveHandler;
  /** Optional list of repo-type suffixes this directive is intended for. Used for warnings only — not enforced here. */
  allowedTypes?: string[];
  description?: string;
}

export class DirectiveRegistry {
  private readonly handlers = new Map<string, RegisteredDirective>();

  register(entry: RegisteredDirective): void {
    const key = `${entry.group}.${entry.subcommand}`;
    this.handlers.set(key, entry);
  }

  resolve(directive: CmrDirective): RegisteredDirective | undefined {
    const { group, subcommand } = directive.parsed;
    return this.handlers.get(`${group}.${subcommand}`);
  }

  list(): RegisteredDirective[] {
    return Array.from(this.handlers.values());
  }
}

export const defaultRegistry = new DirectiveRegistry();
