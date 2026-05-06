/**
 * Generic Resource Commands
 *
 * Factory that produces a full Commander.js command group (list, info, plan,
 * create, update, close, delete, check, apply, sync) from a ResourceAdapter.
 */
import { Command } from "commander";
import chalk from "chalk";
import ora from "ora";
import { getPathResolver, getGitHubBackend } from "@chimera-lab/services";
import { output, printTable, icons, exitWithError, failAndExit } from "../utils/console.js";
// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------
/** Apply OptionDef[] to a Commander Command. */
function addOptions(cmd, options) {
    for (const opt of options) {
        if (opt.required) {
            cmd.requiredOption(opt.flags, opt.description, opt.defaultValue);
        }
        else {
            cmd.option(opt.flags, opt.description, opt.defaultValue);
        }
    }
}
/**
 * Extract the long option name from a flag string.
 * e.g. "-m, --milestone <milestone>" → "milestone"
 *      "-g, --group <group>"         → "group"
 */
function extractGroupOptionKey(flagString) {
    const match = flagString.match(/--(\w[\w-]*)/);
    return match ? match[1].replace(/-([a-z])/g, (_, c) => c.toUpperCase()) : "group";
}
/**
 * Capitalise the first letter of a string.
 */
function capitalise(s) {
    return s.charAt(0).toUpperCase() + s.slice(1);
}
/** Flatten all items from a grouped record into a single array. */
function flattenGroups(groups) {
    const result = [];
    for (const items of Object.values(groups)) {
        result.push(...items);
    }
    return result;
}
// ---------------------------------------------------------------------------
// Factory
// ---------------------------------------------------------------------------
export function createResourceCommand(adapter) {
    const root = new Command(adapter.name).description(`Manage repository ${adapter.name}`);
    const groupKey = extractGroupOptionKey(adapter.groupFlag);
    // -----------------------------------------------------------------------
    // 1. list
    // -----------------------------------------------------------------------
    const listCmd = root
        .command("list")
        .description(`List repository ${adapter.name}`)
        .option("-l, --local", `List ${adapter.singular} definitions from local store`)
        .option(adapter.groupFlag, `Filter by ${adapter.groupLabel} (with --local)`)
        .option("--json", "Output as JSON");
    if (adapter.listRemoteOptions) {
        addOptions(listCmd, adapter.listRemoteOptions);
    }
    listCmd.action(async (options) => {
        const resolver = getPathResolver();
        const repoPath = await resolver.getRepoPath();
        if (!repoPath)
            exitWithError("Not in a git repository");
        const group = options[groupKey];
        // --local
        if (options["local"]) {
            const orgPath = await resolver.getOrgPath();
            const groups = adapter.store.resolveEffective(repoPath, orgPath, group);
            const groupNames = Object.keys(groups);
            if (groupNames.length === 0) {
                output.info(group
                    ? `No ${adapter.singular} definitions found for ${adapter.groupLabel} '${group}'`
                    : `No ${adapter.singular} definitions found`);
                return;
            }
            if (options["json"]) {
                console.log(JSON.stringify(groups, null, 2));
                return;
            }
            const totalItems = groupNames.reduce((sum, g) => sum + (groups[g]?.length ?? 0), 0);
            output.heading(`${capitalise(adapter.singular)} definitions \u2014 ${groupNames.length} ${adapter.groupLabel}(s), ${totalItems} ${adapter.singular}(s)`);
            for (const g of groupNames) {
                const items = groups[g] ?? [];
                console.log();
                console.log(`  ${chalk.bold(chalk.cyan(g))} ${chalk.dim(`(${items.length})`)}`);
                for (const item of items) {
                    const lines = adapter.formatLocalItem(item);
                    for (const line of lines) {
                        console.log(`    ${line}`);
                    }
                }
            }
            return;
        }
        // Default: fetch from GitHub
        const spinner = ora(`Fetching ${adapter.name}...`).start();
        try {
            const backend = await getGitHubBackend(repoPath);
            const filter = adapter.buildListFilter
                ? adapter.buildListFilter(options)
                : undefined;
            const remoteItems = await adapter.listRemote(backend, filter);
            spinner.stop();
            if (options["json"]) {
                console.log(JSON.stringify(remoteItems, null, 2));
                return;
            }
            if (remoteItems.length === 0) {
                output.info(`No ${adapter.name} found`);
                return;
            }
            output.heading(`${capitalise(adapter.name)} (${remoteItems.length})`);
            console.log();
            const rows = remoteItems.map((item) => adapter.formatRemoteRow(item));
            printTable(adapter.listColumns, rows, adapter.listWidths);
        }
        catch (error) {
            spinner.fail(`Failed to fetch ${adapter.name}`);
            exitWithError(String(error));
        }
    });
    // -----------------------------------------------------------------------
    // 2. info <id>
    // -----------------------------------------------------------------------
    root
        .command("info <id>")
        .description(`Show ${adapter.singular} details`)
        .option("--json", "Output as JSON")
        .action(async (id, options) => {
        if (!adapter.getRemote) {
            exitWithError(`info is not supported for ${adapter.name}`);
        }
        const spinner = ora(`Fetching ${adapter.singular} ${id}...`).start();
        try {
            const resolver = getPathResolver();
            const repoPath = await resolver.getRepoPath();
            if (!repoPath)
                failAndExit(spinner, "Not in a git repository");
            const backend = await getGitHubBackend(repoPath);
            const item = await adapter.getRemote(backend, id);
            spinner.stop();
            if (!item) {
                exitWithError(`${capitalise(adapter.singular)} ${id} not found`);
            }
            if (options["json"]) {
                console.log(JSON.stringify(item, null, 2));
                return;
            }
            output.heading(`${capitalise(adapter.singular)} ${adapter.remoteDisplayId(item)}`);
            console.log();
            const lines = adapter.formatLocalItem(adapter.toLocal(item));
            for (const line of lines) {
                console.log(`  ${icons.bullet} ${line}`);
            }
        }
        catch (error) {
            spinner.fail(`Failed to fetch ${adapter.singular}`);
            exitWithError(String(error));
        }
    });
    // -----------------------------------------------------------------------
    // 3. plan
    // -----------------------------------------------------------------------
    const planCmd = root
        .command("plan")
        .description(`Define a ${adapter.singular} locally (no GitHub call)`);
    addOptions(planCmd, adapter.planOptions);
    planCmd.option(adapter.groupFlag, `${capitalise(adapter.groupLabel)} name`, adapter.defaultGroup);
    planCmd.action(async (options) => {
        const resolver = getPathResolver();
        const repoPath = await resolver.getRepoPath();
        if (!repoPath)
            exitWithError("Not in a git repository");
        const group = options[groupKey] ?? adapter.defaultGroup;
        const groups = adapter.store.loadGroups(repoPath);
        const existingItems = Object.values(groups).flat();
        const item = adapter.buildPlanItem(options, group, existingItems);
        adapter.store.upsertItem(repoPath, item, group);
        const displayName = adapter.localDisplayName(item);
        output.success(`${capitalise(adapter.singular)} '${displayName}' defined in ${adapter.groupLabel} '${group}'`);
    });
    // -----------------------------------------------------------------------
    // 4. create
    // -----------------------------------------------------------------------
    const createCmd = root
        .command("create")
        .description(`Create a ${adapter.singular} on GitHub`);
    addOptions(createCmd, adapter.createOptions);
    createCmd.action(async (options) => {
        const spinner = ora(`Creating ${adapter.singular}...`).start();
        try {
            const resolver = getPathResolver();
            const repoPath = await resolver.getRepoPath();
            if (!repoPath)
                failAndExit(spinner, "Not in a git repository");
            const backend = await getGitHubBackend(repoPath);
            const payload = adapter.buildCreatePayload(options);
            const result = await adapter.createRemote(backend, payload);
            spinner.succeed(`Created ${adapter.singular}: ${adapter.remoteDisplayId(result)}`);
        }
        catch (error) {
            spinner.fail(`Failed to create ${adapter.singular}`);
            exitWithError(String(error));
        }
    });
    // -----------------------------------------------------------------------
    // 5. update <id>
    // -----------------------------------------------------------------------
    const updateCmd = root
        .command("update <id>")
        .description(`Update a ${adapter.singular} on GitHub`);
    addOptions(updateCmd, adapter.updateOptions);
    updateCmd.action(async (id, options) => {
        const spinner = ora(`Updating ${adapter.singular} ${id}...`).start();
        try {
            const resolver = getPathResolver();
            const repoPath = await resolver.getRepoPath();
            if (!repoPath)
                failAndExit(spinner, "Not in a git repository");
            const backend = await getGitHubBackend(repoPath);
            const payload = adapter.buildUpdatePayload(options);
            await adapter.updateRemote(backend, id, payload);
            spinner.succeed(`Updated ${adapter.singular} ${id}`);
        }
        catch (error) {
            spinner.fail(`Failed to update ${adapter.singular}`);
            exitWithError(String(error));
        }
    });
    // -----------------------------------------------------------------------
    // 6. close <id>
    // -----------------------------------------------------------------------
    if (adapter.closeRemote) {
        root
            .command("close <id>")
            .description(`Close a ${adapter.singular} on GitHub`)
            .action(async (id) => {
            const spinner = ora(`Closing ${adapter.singular} ${id}...`).start();
            try {
                const resolver = getPathResolver();
                const repoPath = await resolver.getRepoPath();
                if (!repoPath)
                    failAndExit(spinner, "Not in a git repository");
                const backend = await getGitHubBackend(repoPath);
                await adapter.closeRemote(backend, id);
                spinner.succeed(`Closed ${adapter.singular} ${id}`);
            }
            catch (error) {
                spinner.fail(`Failed to close ${adapter.singular}`);
                exitWithError(String(error));
            }
        });
    }
    // -----------------------------------------------------------------------
    // 7. delete <id>
    // -----------------------------------------------------------------------
    root
        .command("delete <id>")
        .description(`Delete a ${adapter.singular}`)
        .option("-l, --local", "Delete from local store instead of GitHub")
        .action(async (id, options) => {
        const resolver = getPathResolver();
        const repoPath = await resolver.getRepoPath();
        if (!repoPath)
            exitWithError("Not in a git repository");
        // --local: search across all groups
        if (options["local"]) {
            const groups = adapter.store.loadGroups(repoPath);
            let removed;
            let removedGroup;
            for (const g of Object.keys(groups)) {
                const result = adapter.store.removeItem(repoPath, g, (item) => adapter.matchKey(item) === id.toLowerCase() ||
                    adapter.localDisplayName(item) === id);
                if (result) {
                    removed = result;
                    removedGroup = g;
                    break;
                }
            }
            if (!removed) {
                output.warning(`No local ${adapter.singular} found matching '${id}'`);
                return;
            }
            output.success(`Deleted local ${adapter.singular} '${adapter.localDisplayName(removed)}' from ${adapter.groupLabel} '${removedGroup}'`);
            return;
        }
        // Remote delete
        if (!adapter.deleteRemote) {
            exitWithError(`Remote delete is not supported for ${adapter.name}`);
        }
        const spinner = ora(`Deleting ${adapter.singular} ${id}...`).start();
        try {
            const backend = await getGitHubBackend(repoPath);
            await adapter.deleteRemote(backend, id);
            spinner.succeed(`Deleted ${adapter.singular}: ${id}`);
        }
        catch (error) {
            spinner.fail(`Failed to delete ${adapter.singular}`);
            exitWithError(String(error));
        }
    });
    // -----------------------------------------------------------------------
    // 8. check
    // -----------------------------------------------------------------------
    const checkCmd = root
        .command("check")
        .description(`Compare local ${adapter.singular} definitions with GitHub`)
        .option(adapter.groupFlag, `Resolve only this ${adapter.groupLabel}`)
        .option("--json", "Output as JSON");
    checkCmd.action(async (options) => {
        const spinner = ora(`Resolving effective ${adapter.name}...`).start();
        try {
            const resolver = getPathResolver();
            const repoPath = await resolver.getRepoPath();
            const orgPath = await resolver.getOrgPath();
            if (!repoPath)
                failAndExit(spinner, "Not in a git repository");
            const group = options[groupKey];
            const groups = adapter.store.resolveEffective(repoPath, orgPath, group);
            const allItems = Object.values(groups).flat();
            spinner.text = `Fetching ${adapter.name} from GitHub...`;
            const backend = await getGitHubBackend(repoPath);
            const remoteItems = await adapter.listRemote(backend);
            spinner.stop();
            const remoteByKey = new Map();
            for (const r of remoteItems) {
                remoteByKey.set(adapter.matchKey(adapter.toLocal(r)), r);
            }
            if (options["json"]) {
                const missing = allItems.filter((item) => !remoteByKey.has(adapter.matchKey(item)));
                const present = allItems.filter((item) => remoteByKey.has(adapter.matchKey(item)));
                console.log(JSON.stringify({ defined: allItems, missing, present }, null, 2));
                return;
            }
            output.heading(`${capitalise(adapter.singular)} Check (${allItems.length} defined)`);
            console.log();
            if (allItems.length === 0) {
                output.info(`No ${adapter.singular} definitions found. Use 'cmr repo ${adapter.name} plan' to define ${adapter.name}.`);
                return;
            }
            const groupNames = Object.keys(groups);
            for (const g of groupNames) {
                const items = groups[g] ?? [];
                console.log();
                console.log(`  ${chalk.bold(chalk.cyan(g))} ${chalk.dim(`(${items.length})`)}`);
                for (const item of items) {
                    const key = adapter.matchKey(item);
                    const displayName = adapter.localDisplayName(item);
                    if (remoteByKey.has(key)) {
                        const remote = remoteByKey.get(key);
                        console.log(`    ${icons.check} ${chalk.green(displayName)} ${chalk.dim(adapter.remoteDisplayId(remote))}`);
                    }
                    else {
                        console.log(`    ${icons.cross} ${chalk.yellow(displayName)}`);
                    }
                }
            }
            const totalMissing = allItems.filter((item) => !remoteByKey.has(adapter.matchKey(item))).length;
            if (totalMissing > 0) {
                console.log();
                output.info(`${totalMissing} ${adapter.singular}(s) missing. Run 'cmr repo ${adapter.name} apply' to create them.`);
            }
        }
        catch (error) {
            spinner.fail(`Failed to check ${adapter.name}`);
            exitWithError(String(error));
        }
    });
    // -----------------------------------------------------------------------
    // 9. apply
    // -----------------------------------------------------------------------
    root
        .command("apply")
        .description(`Apply local ${adapter.singular} definitions to GitHub`)
        .option(adapter.groupFlag, `Apply only this ${adapter.groupLabel}`)
        .option("--overwrite", "Delete and recreate already-existing items")
        .option("--dry-run", "Preview changes without touching GitHub")
        .option("--json", "Output as JSON")
        .action(async (options) => {
        const spinner = ora(`Resolving effective ${adapter.name}...`).start();
        try {
            const resolver = getPathResolver();
            const repoPath = await resolver.getRepoPath();
            const orgPath = await resolver.getOrgPath();
            if (!repoPath)
                failAndExit(spinner, "Not in a git repository");
            const group = options[groupKey];
            const groups = adapter.store.resolveEffective(repoPath, orgPath, group);
            const allItems = Object.values(groups).flat();
            if (allItems.length === 0) {
                spinner.info(`No ${adapter.singular} definitions found`);
                return;
            }
            spinner.text = `Fetching ${adapter.name} from GitHub...`;
            const backend = await getGitHubBackend(repoPath);
            const remoteItems = await adapter.listRemote(backend);
            const remoteByKey = new Map();
            for (const r of remoteItems) {
                remoteByKey.set(adapter.matchKey(adapter.toLocal(r)), r);
            }
            spinner.stop();
            const results = [];
            for (const item of allItems) {
                const key = adapter.matchKey(item);
                const displayName = adapter.localDisplayName(item);
                const exists = remoteByKey.has(key);
                if (exists && !options["overwrite"]) {
                    results.push({ name: displayName, status: "skipped" });
                    continue;
                }
                if (options["dryRun"]) {
                    results.push({ name: displayName, status: "dry-run" });
                    continue;
                }
                if (exists && options["overwrite"]) {
                    const remote = remoteByKey.get(key);
                    const remoteId = adapter.remoteDisplayId(remote);
                    if (adapter.deleteRemote) {
                        await adapter.deleteRemote(backend, remoteId);
                    }
                    else if (adapter.closeRemote) {
                        await adapter.closeRemote(backend, remoteId);
                    }
                }
                await adapter.createRemote(backend, item);
                results.push({
                    name: displayName,
                    status: exists ? "overwritten" : "created",
                });
            }
            if (options["json"]) {
                console.log(JSON.stringify(results, null, 2));
                return;
            }
            const created = results.filter((r) => r.status === "created" || r.status === "overwritten");
            const skipped = results.filter((r) => r.status === "skipped");
            const dryRun = results.filter((r) => r.status === "dry-run");
            output.heading(`${capitalise(adapter.name)} Apply`);
            console.log();
            for (const r of created) {
                console.log(`  ${icons.check} ${chalk.green(r.name)} \u2014 ${r.status}`);
            }
            for (const r of dryRun) {
                console.log(`  ${icons.info} ${chalk.cyan(r.name)} \u2014 would be applied`);
            }
            for (const r of skipped) {
                console.log(`  ${icons.bullet} ${chalk.dim(r.name)} \u2014 skipped (already exists)`);
            }
            console.log();
            if (options["dryRun"]) {
                output.info(`Dry-run: ${dryRun.length} ${adapter.singular}(s) would be applied.`);
            }
            else {
                output.success(`Applied ${created.length} ${adapter.singular}(s). Skipped ${skipped.length}.`);
            }
        }
        catch (error) {
            spinner.fail(`Failed to apply ${adapter.name}`);
            exitWithError(String(error));
        }
    });
    // -----------------------------------------------------------------------
    // 10. sync
    // -----------------------------------------------------------------------
    root
        .command("sync")
        .description(`Pull ${adapter.name} from GitHub into local store`)
        .option(adapter.groupFlag, `Group name to store synced ${adapter.name} under`, "synced")
        .action(async (options) => {
        const spinner = ora(`Syncing ${adapter.name}...`).start();
        try {
            const resolver = getPathResolver();
            const repoPath = await resolver.getRepoPath();
            if (!repoPath)
                failAndExit(spinner, "Not in a git repository");
            const backend = await getGitHubBackend(repoPath);
            const remoteItems = await adapter.listRemote(backend);
            const localItems = remoteItems.map((r) => adapter.toLocal(r));
            const targetGroup = options[groupKey] ?? "synced";
            if (adapter.store.hasSyncSection()) {
                const syncGroups = adapter.store.loadSyncGroups(repoPath);
                syncGroups[targetGroup] = localItems;
                adapter.store.saveSyncGroups(repoPath, syncGroups);
            }
            else {
                const groups = adapter.store.loadGroups(repoPath);
                groups[targetGroup] = localItems;
                adapter.store.saveGroups(repoPath, groups);
            }
            spinner.succeed(`Synced ${localItems.length} ${adapter.name} into ${adapter.groupLabel} '${targetGroup}'`);
        }
        catch (error) {
            spinner.fail(`Failed to sync ${adapter.name}`);
            exitWithError(String(error));
        }
    });
    return root;
}
//# sourceMappingURL=resource-commands.js.map