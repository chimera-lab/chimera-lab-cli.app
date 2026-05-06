export interface TechStackEntry {
    name: string;
    category: string;
    version?: string;
    markerFile: string;
}
/**
 * Infer the technology stack of a repository by reading marker files.
 */
export declare function inferTechStack(repoPath: string): TechStackEntry[];
//# sourceMappingURL=tech-stack-inferrer.d.ts.map