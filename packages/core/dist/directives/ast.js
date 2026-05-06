/**
 * Layout Directive AST
 *
 * Discriminated-union node types for the recursive-descent directive parser.
 * Only layout directives (`<list>`, `<table>`) and their children (`<data>`,
 * nested `<cmr>`) are modelled here.  Legacy flat directives keep their
 * existing representation in `template-directives.ts`.
 *
 * Naming convention mirrors the HTML-comment syntax used in markdown files:
 *   <!-- <list order="unordered" text="topics.*.name"> -->
 *     <!-- <data name="topics"> -->
 *       <!-- <cmr cmd="org.topic[output=json]"> -->
 *       <!-- </cmr> -->
 *     <!-- </data> -->
 *   <!-- </list> -->
 */
export {};
//# sourceMappingURL=ast.js.map