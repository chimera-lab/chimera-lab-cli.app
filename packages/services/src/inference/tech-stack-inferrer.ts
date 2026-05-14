import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";

export interface TechStackEntry {
  name: string;
  category: string;
  version?: string;
  markerFile: string;
}

/**
 * Infer the technology stack of a repository by reading marker files.
 */
export function inferTechStack(repoPath: string): TechStackEntry[] {
  const results: TechStackEntry[] = [];

  // Node.js / npm
  const pkgJson = join(repoPath, "package.json");
  if (existsSync(pkgJson)) {
    try {
      const pkg = JSON.parse(readFileSync(pkgJson, "utf-8")) as Record<string, unknown>;
      const engines = pkg["engines"] as Record<string, string> | undefined;
      results.push({
        name: "Node.js",
        category: "Runtime",
        version: engines?.["node"],
        markerFile: "package.json",
      });

      const deps: Record<string, string> = {
        ...(pkg["dependencies"] as Record<string, string> | undefined),
        ...(pkg["devDependencies"] as Record<string, string> | undefined),
      };
      if (deps["typescript"])
        results.push({
          name: "TypeScript",
          category: "Language",
          version: deps["typescript"],
          markerFile: "package.json",
        });
      if (deps["react"])
        results.push({
          name: "React",
          category: "Framework",
          version: deps["react"],
          markerFile: "package.json",
        });
      if (deps["vue"])
        results.push({
          name: "Vue",
          category: "Framework",
          version: deps["vue"],
          markerFile: "package.json",
        });
      if (deps["svelte"])
        results.push({
          name: "Svelte",
          category: "Framework",
          version: deps["svelte"],
          markerFile: "package.json",
        });
      if (deps["express"])
        results.push({
          name: "Express",
          category: "Framework",
          version: deps["express"],
          markerFile: "package.json",
        });
      if (deps["fastify"])
        results.push({
          name: "Fastify",
          category: "Framework",
          version: deps["fastify"],
          markerFile: "package.json",
        });
      if (deps["commander"])
        results.push({
          name: "Commander (CLI)",
          category: "Tooling",
          version: deps["commander"],
          markerFile: "package.json",
        });
      if (deps["vitest"])
        results.push({
          name: "Vitest",
          category: "Testing",
          version: deps["vitest"],
          markerFile: "package.json",
        });
      if (deps["jest"])
        results.push({
          name: "Jest",
          category: "Testing",
          version: deps["jest"],
          markerFile: "package.json",
        });
    } catch {
      /* ignore parse errors */
    }
  }

  // Python
  const pyproject = join(repoPath, "pyproject.toml");
  const requirementsTxt = join(repoPath, "requirements.txt");
  if (existsSync(pyproject)) {
    results.push({ name: "Python", category: "Language", markerFile: "pyproject.toml" });
    try {
      const content = readFileSync(pyproject, "utf-8");
      if (content.includes("fastapi"))
        results.push({ name: "FastAPI", category: "Framework", markerFile: "pyproject.toml" });
      if (content.includes("django"))
        results.push({ name: "Django", category: "Framework", markerFile: "pyproject.toml" });
      if (content.includes("flask"))
        results.push({ name: "Flask", category: "Framework", markerFile: "pyproject.toml" });
      if (content.includes("click") || content.includes("typer"))
        results.push({
          name: "CLI (click/typer)",
          category: "Tooling",
          markerFile: "pyproject.toml",
        });
    } catch {
      /* ignore */
    }
  } else if (existsSync(requirementsTxt)) {
    results.push({ name: "Python", category: "Language", markerFile: "requirements.txt" });
  }

  // PHP / Laravel
  const composerJson = join(repoPath, "composer.json");
  if (existsSync(composerJson)) {
    try {
      const composer = JSON.parse(readFileSync(composerJson, "utf-8")) as Record<string, unknown>;
      results.push({ name: "PHP", category: "Language", markerFile: "composer.json" });
      const require = (composer["require"] ?? {}) as Record<string, string>;
      if (require["laravel/framework"])
        results.push({
          name: "Laravel",
          category: "Framework",
          version: require["laravel/framework"],
          markerFile: "composer.json",
        });
    } catch {
      /* ignore */
    }
  }

  // Docker
  if (
    existsSync(join(repoPath, "Dockerfile")) ||
    existsSync(join(repoPath, "docker-compose.yml")) ||
    existsSync(join(repoPath, "docker-compose.yaml"))
  ) {
    results.push({ name: "Docker", category: "Tooling", markerFile: "Dockerfile/docker-compose" });
  }

  // Go
  if (existsSync(join(repoPath, "go.mod"))) {
    results.push({ name: "Go", category: "Language", markerFile: "go.mod" });
  }

  // Rust
  if (existsSync(join(repoPath, "Cargo.toml"))) {
    results.push({ name: "Rust", category: "Language", markerFile: "Cargo.toml" });
  }

  // Makefile
  if (existsSync(join(repoPath, "Makefile"))) {
    results.push({ name: "Make", category: "Tooling", markerFile: "Makefile" });
  }

  return results;
}
