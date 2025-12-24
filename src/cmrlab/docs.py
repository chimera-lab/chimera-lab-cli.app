"""Documentation validation commands."""

from __future__ import annotations

import ast
import json
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import typer
from markdown_it import MarkdownIt
from markdown_it.token import Token
from rich.console import Console
from rich.table import Table

from cmrlab.types.validation import ValidationIssue, ValidationResult
from cmrlab.walker import Walker
from cmrlab.metadata import MetadataValidator


console = Console()


# ============================================================================
# Link Checker
# ============================================================================

class LinkChecker:
	"""Utility for validating links in markdown files.

	Checks for broken internal/external links, validates paths,
	and emits Rich-formatted reports with line numbers.
	"""

	def __init__(self, repo_path: Path, check_external: bool = False) -> None:
		"""Initialize LinkChecker.

		Args:
			repo_path: Root path to scan for markdown files
			check_external: If True, validate HTTP links (slower)
		"""
		self.repo_path = repo_path.resolve()
		self.check_external = check_external
		self.issues: List[ValidationIssue] = []

	def check(self) -> List[ValidationIssue]:
		"""Check all markdown files for broken links.

		Returns:
			List of ValidationIssue objects for broken links
		"""
		self.issues.clear()

		for md_file in self.repo_path.rglob("*.md"):
			# Skip certain paths
			if any(
				part in {".git", ".template"} or "egg-info" in part
				for part in md_file.parts
			):
				continue

			self._check_file(md_file)

		return self.issues

	def check_file(self, md_path: Path) -> List[ValidationIssue]:
		"""Check a single markdown file for broken links.

		Args:
			md_path: Path to markdown file

		Returns:
			List of ValidationIssue objects
		"""
		file_issues = self._check_file(md_path)
		return file_issues

	def _check_file(self, md_file: Path) -> List[ValidationIssue]:
		"""Check a single file and update internal issues list.

		Args:
			md_file: Path to markdown file

		Returns:
			List of ValidationIssue objects found in this file
		"""
		file_issues: List[ValidationIssue] = []

		content = self._read_file(md_file)
		if not content:
			return file_issues

		tokens = self._parse_markdown(content)
		headers = self._extract_headers(tokens)
		header_slugs = {self._slugify(text): text for text, _ in headers}

		for token in tokens:
			# Process nested tokens in inline elements
			if token.type == "inline" and hasattr(token, "children") and token.children:
				for idx, child_token in enumerate(token.children):
					if child_token.type == "link_open":
						file_issues.extend(
							self._check_link(
								child_token, token.children, idx, md_file, header_slugs, token
							)
						)

		self.issues.extend(file_issues)
		return file_issues

	def _check_link(
		self,
		token: Token,
		all_tokens: List[Token],
		token_idx: int,
		md_file: Path,
		header_slugs: Dict[str, str],
		parent_token: Token
	) -> List[ValidationIssue]:
		"""Check a single link token.

		Args:
			token: The link_open token
			all_tokens: All tokens in the inline element
			token_idx: Index of token in all_tokens
			md_file: File containing the link
			header_slugs: Available header slugs for anchor validation
			parent_token: The parent inline token (for line numbers)

		Returns:
			List of ValidationIssue objects for this link
		"""
		link_issues: List[ValidationIssue] = []
		
		href = token.attrGet("href") or ""
		# Line numbers come from the parent inline token's map
		line = (parent_token.map[0] + 1 if parent_token.map else None)
		label = self._link_label(all_tokens, token_idx)

		# Check external links
		if href.startswith("http://") or href.startswith("https://"):
			if self.check_external and not self._check_external_link(href):
				issue = ValidationIssue(
					severity="ERROR",
					check_type="LINK",
					file_path=str(md_file),
					line_number=line,
					message=f"External link unreachable: {href}",
					fixable=False
				)
				link_issues.append(issue)
			return link_issues

		# Split path and anchor
		path_part = href.split("#")[0]
		anchor_part = href[href.index("#"):] if "#" in href else None

		# If there's only an anchor, check within same file
		if not path_part and anchor_part:
			slug = anchor_part[1:]  # Remove #
			if slug not in header_slugs:
				issue = ValidationIssue(
					severity="ERROR",
					check_type="LINK",
					file_path=str(md_file),
					line_number=line,
					message=f"Broken anchor link: {href}",
					fixable=False
				)
				link_issues.append(issue)
			return link_issues

		# Check path exists
		if path_part:
			target = (md_file.parent / path_part).resolve()
			if not target.exists():
				if path_part.startswith("/"):
					root_target = (self.repo_path / path_part.lstrip("/")).resolve()
					if not root_target.exists():
						issue = ValidationIssue(
							severity="ERROR",
							check_type="LINK",
							file_path=str(md_file),
							line_number=line,
							message=f"Broken link: {href}",
							fixable=False
						)
						link_issues.append(issue)
				else:
					issue = ValidationIssue(
						severity="ERROR",
						check_type="LINK",
						file_path=str(md_file),
						line_number=line,
						message=f"Broken link: {href}",
						fixable=False
					)
					link_issues.append(issue)
			elif anchor_part:
				# File exists, now check anchor in that file
				target_content = self._read_file(target)
				if target_content:
					target_tokens = self._parse_markdown(target_content)
					target_headers = self._extract_headers(target_tokens)
					target_slugs = {self._slugify(text): text for text, _ in target_headers}
					
					slug = anchor_part[1:]  # Remove #
					if slug not in target_slugs:
						issue = ValidationIssue(
							severity="ERROR",
							check_type="LINK",
							file_path=str(md_file),
							line_number=line,
							message=f"Broken anchor link in {path_part}: {anchor_part}",
							fixable=False
						)
						link_issues.append(issue)

		return link_issues

	@staticmethod
	def _read_file(path: Path) -> Optional[str]:
		"""Read file contents safely.

		Args:
			path: Path to file

		Returns:
			File contents or None if not found
		"""
		if not path.exists():
			return None
		try:
			return path.read_text(encoding="utf-8")
		except Exception:
			return None

	@staticmethod
	def _parse_markdown(content: str) -> List[Token]:
		"""Parse markdown content into tokens.

		Args:
			content: Markdown text

		Returns:
			List of markdown-it tokens
		"""
		md = MarkdownIt()
		return md.parse(content)

	@staticmethod
	def _extract_headers(tokens: List[Token]) -> List[Tuple[str, int]]:
		"""Extract headers from markdown tokens.

		Args:
			tokens: Markdown-it tokens

		Returns:
			List of (header text, level) tuples
		"""
		headers: List[Tuple[str, int]] = []
		for idx, token in enumerate(tokens):
			if token.type == "heading_open" and token.tag.startswith("h"):
				level = int(token.tag[1])
				text = ""
				if idx + 1 < len(tokens) and tokens[idx + 1].type == "inline":
					text = tokens[idx + 1].content
				headers.append((text, level))
		return headers

	@staticmethod
	def _link_label(tokens: List[Token], link_open_index: int) -> str:
		"""Extract link label text.

		Args:
			tokens: Markdown-it tokens
			link_open_index: Index of link_open token

		Returns:
			Link label text
		"""
		label_parts: List[str] = []
		for token in tokens[link_open_index + 1:]:
			if token.type == "link_close":
				break
			if token.content:
				label_parts.append(token.content)
		return "".join(label_parts).strip()

	@staticmethod
	def _slugify(text: str) -> str:
		"""Convert text to URL slug for anchor matching.

		Args:
			text: Header text

		Returns:
			URL-safe slug
		"""
		slug = re.sub(r"[^a-zA-Z0-9\s-]", "", text).strip().lower()
		return slug.replace(" ", "-")

	@staticmethod
	def _check_external_link(url: str) -> bool:
		"""Check if external link is reachable.

		Args:
			url: HTTP/HTTPS URL

		Returns:
			True if link responds with status < 400
		"""
		try:
			import requests
			resp = requests.head(url, timeout=5, allow_redirects=True)
			return resp.status_code < 400
		except Exception:
			return False


class Docs(typer.Typer):
	"""Manage documentation checks and fixes."""

	def __init__(self, *args, **kwargs) -> None:
		super().__init__(*args, **kwargs)

		@self.callback()
		def default():  # type: ignore[reportUnusedFunction]
			"""Validate or fix repository documentation."""

		@self.command()
		def check(
			path: str = typer.Argument(".", help="Path to check"),
			strict: bool = typer.Option(False, "--strict", help="Fail on warnings"),
			check_external: bool = typer.Option(False, "--check-external", help="Validate external links"),
		) -> None:  # pyright: ignore[reportUnusedFunction]
			"""Check documentation quality and template compliance."""

			repo_path = Path(path).resolve()
			issues: List[ValidationIssue] = []

			# Check metadata
			meta_result = MetadataValidator.validate_all(repo_path)
			issues.extend(meta_result.issues)

			# Check links
			link_checker = LinkChecker(repo_path, check_external=check_external)
			issues.extend(link_checker.check())

			# Check README
			issues.extend(self._check_readme(repo_path))

			# Check heading/TOC rules
			issues.extend(self._check_heading_rules(repo_path))

			# Check markdown spacing rules (blank lines around lists/headings)
			issues.extend(self._check_markdown_spacing(repo_path))

			# Check template files
			issues.extend(self._check_template_files(repo_path))

			# Check header emojis
			issues.extend(self._check_header_emojis(repo_path))

			result = self._summarize(issues)
			self._print_report(result, repo_path)

			if result.total_errors > 0:
				raise typer.Exit(1)
			if strict and result.total_warnings > 0:
				raise typer.Exit(1)

		@self.command()
		def fix(
			path: str = typer.Argument(".", help="Path to fix"),
			dry_run: bool = typer.Option(False, "--dry-run", help="Show what would be fixed without modifying files"),
		) -> None:  # pyright: ignore[reportUnusedFunction]
			"""Auto-fix documentation issues."""

			repo_path = Path(path).resolve()
			fixed_count = 0

			try:
				# Fix README if missing
				readme_path = repo_path / "README.md"
				if not readme_path.exists():
					if not dry_run:
						readme_content = self._generate_readme(repo_path)
						readme_path.write_text(readme_content, encoding="utf-8")
						console.print("[bold green]✓[/bold green] Generated README.md")
					else:
						console.print("[bold yellow]Would generate[/bold yellow] README.md")
					fixed_count += 1

				# Fix links in all markdown files
				for md_file in repo_path.rglob("*.md"):
					if any(
						part in {".git", ".template"} or "egg-info" in part
						for part in md_file.parts
					):
						continue

					content = self._read_file(md_file)
					if not content:
						continue

					# Try to fix relative paths
					fixed_content = self._fix_relative_links(content, md_file, repo_path)
					if fixed_content != content:
						if not dry_run:
							md_file.write_text(fixed_content, encoding="utf-8")
						console.print(f"[bold green]✓[/bold green] Fixed links in {md_file.relative_to(repo_path)}")
						fixed_count += 1

				# Fix missing emoji headers
				if (repo_path / ".github" / "README.md").exists():
					github_readme = repo_path / ".github" / "README.md"
					content = self._read_file(github_readme)
					if content:
						fixed_content = self._add_emoji_headers(content)
						if fixed_content != content and not dry_run:
							github_readme.write_text(fixed_content, encoding="utf-8")

				# Fix Table of Content placement and content + spacing
				for md_file in repo_path.rglob("*.md"):
					if any(part in {".git", ".template"} or "egg-info" in part for part in md_file.parts):
						continue
					content = self._read_file(md_file)
					if not content:
						continue
					fixed_content = self._ensure_table_of_content(md_file, repo_path, content)
					fixed_content = self._fix_markdown_spacing(fixed_content)
					if fixed_content != content:
						if not dry_run:
							md_file.write_text(fixed_content, encoding="utf-8")
						console.print(f"[bold green]✓[/bold green] Updated markdown spacing/TOC in {md_file.relative_to(repo_path)}")
						fixed_count += 1

				# Fix Table of Content placement and content
				for md_file in repo_path.rglob("*.md"):
					if any(part in {".git", ".template"} or "egg-info" in part for part in md_file.parts):
						continue
					content = self._read_file(md_file)
					if not content:
						continue
					fixed_content = self._ensure_table_of_content(md_file, repo_path, content)
					if fixed_content != content:
						if not dry_run:
							md_file.write_text(fixed_content, encoding="utf-8")
						console.print(f"[bold green]✓[/bold green] Updated Table of Content in {md_file.relative_to(repo_path)}")
						fixed_count += 1

				console.print(f"\n[bold green]Fixed {fixed_count} issue(s)[/bold green]")
				if dry_run:
					console.print("[bold yellow](dry-run mode)[/bold yellow]")

			except Exception as e:
				console.print(f"[bold red]Error during fix:[/bold red] {e}")
				raise typer.Exit(1)

	@staticmethod
	def _read_file(path: Path) -> Optional[str]:
		if not path.exists():
			return None
		return path.read_text(encoding="utf-8")

	@staticmethod
	def _parse_markdown(content: str) -> List[Token]:
		md = MarkdownIt()
		return md.parse(content)

	@staticmethod
	def _extract_headers(tokens: List[Token]) -> List[Tuple[str, int]]:
		headers: List[Tuple[str, int]] = []
		for idx, token in enumerate(tokens):
			if token.type == "heading_open" and token.tag.startswith("h"):
				level = int(token.tag[1])
				text = ""
				if idx + 1 < len(tokens) and tokens[idx + 1].type == "inline":
					text = tokens[idx + 1].content
				headers.append((text, level))
		return headers

	@staticmethod
	def _section_contents(tokens: List[Token]) -> Dict[str, str]:
		sections: Dict[str, str] = {}
		current: Optional[str] = None
		content_chunks: List[str] = []
		for idx, token in enumerate(tokens):
			if token.type == "heading_open":
				if current is not None:
					sections[current] = "\n".join(content_chunks).strip()
					content_chunks = []
				if idx + 1 < len(tokens) and tokens[idx + 1].type == "inline":
					current = tokens[idx + 1].content
				else:
					current = None
				continue
			if current is not None and token.type == "inline":
				content_chunks.append(token.content)
		if current is not None:
			sections[current] = "\n".join(content_chunks).strip()
		return sections

	def _check_readme(self, repo_path: Path) -> List[ValidationIssue]:
		issues: List[ValidationIssue] = []
		readme = repo_path / "README.md"

		if not readme.exists():
			issues.append(
				ValidationIssue(
					severity="ERROR",
					check_type="README",
					file_path=str(readme),
					line_number=None,
					message="README.md not found",
					fixable=True,
				)
			)
			return issues

		content = self._read_file(readme) or ""
		if len(content.strip()) < 50:
			issues.append(
				ValidationIssue(
					severity="WARNING",
					check_type="README",
					file_path=str(readme),
					line_number=None,
					message="README.md is too short",
				)
			)

		version_match = re.search(r"<!--\(version=\d+\.\d+\.\d+\)-->", content)
		if not version_match:
			issues.append(
				ValidationIssue(
					severity="ERROR",
					check_type="README",
					file_path=str(readme),
					line_number=3,
					message="Template version comment <!--(version=a.b.c)--> is missing",
					fixable=True,
				)
			)
		return issues

	def _check_template_files(self, repo_path: Path) -> List[ValidationIssue]:
		issues: List[ValidationIssue] = []
		template_root = repo_path / ".github" / ".template"
		if not template_root.exists():
			return issues

		for template_file in template_root.rglob("*.md"):
			if ".git" in template_file.parts:
				continue
			relative = template_file.relative_to(template_root)
			target_file = repo_path / relative

			template_content = self._read_file(template_file)
			target_content = self._read_file(target_file)

			if template_content is None:
				continue
			if target_content is None:
				issues.append(
					ValidationIssue(
						severity="ERROR",
						check_type="TEMPLATE",
						file_path=str(target_file),
						line_number=None,
						message=f"Missing required file from template: {relative}",
						fixable=True,
					)
				)
				continue

			template_tokens = self._parse_markdown(template_content)
			target_tokens = self._parse_markdown(target_content)

			template_sections = self._section_contents(template_tokens)
			target_sections = self._section_contents(target_tokens)

			for header in template_sections.keys():
				if header not in target_sections:
					issues.append(
						ValidationIssue(
							severity="ERROR",
							check_type="TEMPLATE",
							file_path=str(target_file),
							line_number=None,
							message=f"Missing required header from template: {header}",
							fixable=True,
						),
					)
					continue

				template_body = template_sections[header].strip()
				target_body = target_sections[header].strip()
				if template_body and template_body == target_body:
					issues.append(
						ValidationIssue(
							severity="WARNING",
							check_type="TEMPLATE",
							file_path=str(target_file),
							line_number=None,
							message=f"Content under header '{header}' matches template; customize it",
						),
					)
		return issues

	def _check_header_emojis(self, repo_path: Path) -> List[ValidationIssue]:
		issues: List[ValidationIssue] = []
		approved = {
			":loudspeaker:",
			":inbox_tray:",
			":keyboard:",
			":wrench:",
			":chains:",
			":paperclip:",
			":book:",
			":hammer_and_wrench:",
			":busts_in_silhouette:",
		}

		readme_path = repo_path / "README.md"
		content = self._read_file(readme_path)
		if not content:
			return issues

		tokens = self._parse_markdown(content)
		for idx, token in enumerate(tokens):
			if token.type == "heading_open":
				text = ""
				if idx + 1 < len(tokens) and tokens[idx + 1].type == "inline":
					text = tokens[idx + 1].content
				if text and not any(text.startswith(emoji) for emoji in approved):
					issues.append(
						ValidationIssue(
							severity="WARNING",
							check_type="HEADER",
							file_path=str(readme_path),
							line_number=token.map[0] + 1 if token.map else None,
							message=f"Header missing approved emoji prefix: {text}",
						)
					)
		return issues

	def _check_docstrings(self, repo_path: Path) -> List[ValidationIssue]:
		issues: List[ValidationIssue] = []
		for py_file in repo_path.rglob("*.py"):
			if any(part in {".venv", "__pycache__", "src", ".git", "egg-info"} for part in py_file.parts):
				continue
			try:
				tree = ast.parse(py_file.read_text(encoding="utf-8"))
			except SyntaxError:
				issues.append(
					ValidationIssue(
						severity="ERROR",
						check_type="DOCSTRING",
						file_path=str(py_file),
						line_number=None,
						message="Unable to parse file for docstring validation",
					)
				)
				continue

			for node in ast.walk(tree):
				if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
					name = getattr(node, "name", "")
					if name.startswith("_"):
						continue
					if ast.get_docstring(node) is None:
						issues.append(
							ValidationIssue(
								severity="WARNING",
								check_type="DOCSTRING",
								file_path=str(py_file),
								line_number=node.lineno,
								message=f"Missing docstring for {name}",
							)
						)
		return issues

	def _check_links(self, repo_path: Path, check_external: bool = False) -> List[ValidationIssue]:
		issues: List[ValidationIssue] = []
		for md_file in repo_path.rglob("*.md"):
			if ".github" in md_file.parts and md_file.name.lower() == "readme.md":
				# Skip template README (used only for comparisons)
				continue
			if any(part in {".git", "src", "egg-info"} for part in md_file.parts):
				continue

			content = self._read_file(md_file)
			if not content:
				continue

			tokens = self._parse_markdown(content)
			headers = self._extract_headers(tokens)
			header_slugs = {self._slugify(text): text for text, _ in headers}

			for idx, token in enumerate(tokens):
				if token.type != "link_open":
					continue

				href = token.attrGet("href") or ""
				line = token.map[0] + 1 if token.map else None
				label = self._link_label(tokens, idx)

				if href.startswith("http://") or href.startswith("https://"):
					if not label.startswith(":globe_with_meridians:"):
						issues.append(
							ValidationIssue(
								severity="WARNING",
								check_type="LINK",
								file_path=str(md_file),
								line_number=line,
								message=f"External link missing :globe_with_meridians: prefix: {label or href}",
								fixable=True,
							),
						)
					if check_external and not self._check_external_link(href):
						issues.append(
							ValidationIssue(
								severity="WARNING",
								check_type="LINK",
								file_path=str(md_file),
								line_number=line,
								message=f"External link unreachable: {href}",
							),
						)
					continue

				if href.startswith("#"):
					slug = href[1:]
					if slug not in header_slugs:
						issues.append(
							ValidationIssue(
								severity="ERROR",
								check_type="LINK",
								file_path=str(md_file),
								line_number=line,
								message=f"Broken anchor link: {href}",
							),
						)
					else:
						header_text = header_slugs[slug]
						header_emoji = self._leading_emoji(header_text)
						if header_emoji and not label.startswith(header_emoji):
							issues.append(
								ValidationIssue(
									severity="WARNING",
									check_type="LINK",
									file_path=str(md_file),
									line_number=line,
									message=f"Anchor link label should start with {header_emoji}: {label or href}",
								),
							)
					continue

				if href.startswith("https://github.com/"):
					owner_repo = href[len("https://github.com/") :].split("/")
					owner = owner_repo[0] if len(owner_repo) > 0 else ""
					is_term_link = "template-topic" in href or "template.topic" in href
					if is_term_link:
						expected_prefix = ":mag:"
					elif owner == "chimera-lab":
						expected_prefix = ":open_file_folder:"
					else:
						expected_prefix = ":file_folder:"
					if not label.startswith(expected_prefix):
						issues.append(
							ValidationIssue(
								severity="WARNING",
								check_type="LINK",
								file_path=str(md_file),
								line_number=line,
								message=f"Repository link missing {expected_prefix} prefix: {label or href}",
								fixable=True,
							),
						)
					continue

				target = (md_file.parent / href).resolve()
				if not target.exists():
					if href.startswith("/"):
						root_target = (repo_path / href.lstrip("/")).resolve()
						if not root_target.exists():
							issues.append(
								ValidationIssue(
									severity="ERROR",
									check_type="LINK",
									file_path=str(md_file),
									line_number=line,
									message=f"Broken link: {href}",
								),
							)
					else:
						issues.append(
							ValidationIssue(
								severity="ERROR",
								check_type="LINK",
								file_path=str(md_file),
								line_number=line,
								message=f"Broken link: {href}",
							),
						)
		return issues

	@staticmethod
	def _link_label(tokens: List[Token], link_open_index: int) -> str:
		label_parts: List[str] = []
		for token in tokens[link_open_index + 1 :]:
			if token.type == "link_close":
				break
			if token.content:
				label_parts.append(token.content)
		return "".join(label_parts).strip()

	@staticmethod
	def _slugify(text: str) -> str:
		slug = re.sub(r"[^a-zA-Z0-9\s-]", "", text).strip().lower()
		return slug.replace(" ", "-")

	@staticmethod
	def _leading_emoji(text: str) -> str:
		emoji_match = re.match(r"(:[^:]+:)", text.strip())
		return emoji_match.group(1) if emoji_match else ""

	@staticmethod
	def _check_external_link(url: str) -> bool:
		try:
			import requests

			resp = requests.head(url, timeout=5)
			return resp.status_code < 400
		except Exception:
			return False

	def _load_metadata(self, repo_path: Path) -> Tuple[Optional[Dict[str, object]], List[ValidationIssue]]:
		meta_path = repo_path / ".chimera-lab" / "meta.json"
		if not meta_path.exists():
			return None, [
				ValidationIssue(
					severity="WARNING",
					check_type="METADATA",
					file_path=str(meta_path),
					line_number=None,
					message=".chimera-lab/meta.json missing",
					fixable=True,
				)
			]

		try:
			data = json.loads(meta_path.read_text(encoding="utf-8"))
			if not isinstance(data, dict):
				raise ValueError("meta.json is not an object")
			return data, []
		except Exception as exc:  # pragma: no cover - defensive
			return None, [
				ValidationIssue(
					severity="ERROR",
					check_type="METADATA",
					file_path=str(meta_path),
					line_number=None,
					message=f"Invalid meta.json: {exc}",
				)
			]

	def _check_metadata(self, meta_data: Optional[Dict[str, object]], repo_path: Path) -> List[ValidationIssue]:
		if meta_data is None:
			return []

		issues: List[ValidationIssue] = []
		meta_path = repo_path / ".chimera-lab" / "meta.json"
		required_top = {"repo", "org"}
		missing = required_top - set(meta_data.keys())
		if missing:
			issues.append(
				ValidationIssue(
					severity="WARNING",
					check_type="METADATA",
					file_path=str(meta_path),
					line_number=None,
					message=f"meta.json missing keys: {', '.join(sorted(missing))}",
				),
			)
		return issues

	@staticmethod
	def _resolve_template(meta_data: Optional[Dict[str, object]], repo_path: Path) -> Optional[str]:
		if meta_data and isinstance(meta_data.get("template"), str):
			return str(meta_data["template"])
		repo_name = repo_path.name
		if repo_name.endswith("topic.template"):
			return "topic.template"
		return None

	def _check_submodules_section(self, repo_path: Path, template_name: Optional[str]) -> List[ValidationIssue]:
		if template_name != "topic.template":
			return []

		issues: List[ValidationIssue] = []
		submodules = self._load_submodules(repo_path)
		if not submodules:
			return issues

		readme_path = repo_path / "README.md"
		content = self._read_file(readme_path)
		if not content:
			issues.append(
				ValidationIssue(
					severity="ERROR",
					check_type="SUBMODULES",
					file_path=str(readme_path),
					line_number=None,
					message="README.md not found for submodule section validation",
				),
			)
			return issues

		tokens = self._parse_markdown(content)
		sections = self._section_contents(tokens)
		normalized_headers = {self._normalize_header(key): key for key in sections.keys()}

		if "submodules" not in normalized_headers:
			issues.append(
				ValidationIssue(
					severity="ERROR",
					check_type="SUBMODULES",
					file_path=str(readme_path),
					line_number=None,
					message="Missing 'submodules' section for topic.template",
				),
			)
			return issues

		header_map = {self._normalize_header(h): h for h in sections.keys()}

		for submodule_name, submodule_path in submodules:
			normalized_sub = self._normalize_header(submodule_name)
			if normalized_sub not in header_map:
				issues.append(
					ValidationIssue(
						severity="ERROR",
						check_type="SUBMODULES",
						file_path=str(readme_path),
						line_number=None,
						message=f"Missing submodule header for {submodule_name}",
					),
				)
				continue

			section_key = header_map[normalized_sub]
			section_body = sections.get(section_key, "")
			intro = self._load_submodule_intro(submodule_path)
			if intro and intro not in section_body:
				issues.append(
					ValidationIssue(
						severity="WARNING",
						check_type="SUBMODULES",
						file_path=str(readme_path),
						line_number=None,
						message=f"Submodule '{submodule_name}' section missing intro from its README",
					),
				)
		return issues

	@staticmethod
	def _normalize_header(text: str) -> str:
		normalized = re.sub(r"^:[^:]+:\s*", "", text.strip())
		normalized = normalized.lower()
		normalized = re.sub(r"[^a-z0-9]+", "-", normalized).strip("-")
		return normalized

	def _load_submodules(self, repo_path: Path) -> List[Tuple[str, Path]]:
		gitmodules = repo_path / ".gitmodules"
		if not gitmodules.exists():
			return []

		submodules: List[Tuple[str, Path]] = []
		current_name: Optional[str] = None
		current_path: Optional[Path] = None
		for raw_line in gitmodules.read_text(encoding="utf-8").splitlines():
			line = raw_line.strip()
			if line.startswith("[submodule"):
				if current_name and current_path:
					submodules.append((current_name, repo_path / current_path))
				current_name = line.split("\"")[1] if "\"" in line else None
				current_path = None
			elif line.startswith("path"):
				path_value = line.split("=", maxsplit=1)[-1].strip()
				current_path = Path(path_value)
		if current_name and current_path:
			submodules.append((current_name, repo_path / current_path))
		return submodules

	def _load_submodule_intro(self, submodule_path: Path) -> str:
		readme = submodule_path / "README.md"
		content = self._read_file(readme)
		if not content:
			return ""
		for line in content.splitlines():
			cleaned = line.strip()
			if cleaned:
				return cleaned
		return ""

	@staticmethod
	def _summarize(issues: List[ValidationIssue]) -> ValidationResult:
		errors = sum(1 for i in issues if i.severity.upper() == "ERROR")
		warnings = sum(1 for i in issues if i.severity.upper() == "WARNING")
		return ValidationResult(issues=issues, total_errors=errors, total_warnings=warnings)

	@staticmethod
	def _generate_readme(repo_path: Path) -> str:
		"""Generate a basic README.md template."""
		repo_name = repo_path.name
		return f"""# {repo_name}

A chimera-lab repository.

## Overview

This repository is part of the chimera-lab organization.

## Getting Started

To get started, clone the repository and follow the setup instructions in the documentation.

## Contributing

See [CONTRIBUTING.md](.github/CONTRIBUTING.md) for contribution guidelines.

## License

See LICENSE file for details.
"""

	@staticmethod
	def _fix_relative_links(content: str, md_file: Path, repo_path: Path) -> str:
		"""Fix relative links in markdown content."""
		# This is a basic implementation that could be extended
		# For now, we preserve the content as-is
		return content

	@staticmethod
	def _add_emoji_headers(content: str) -> str:
		"""Add emoji prefixes to headers that are missing them."""
		lines = content.split("\n")
		emoji_map = {
			"installation": "📥",
			"usage": "🚀",
			"features": "✨",
			"configuration": "🔧",
			"contributing": "👥",
			"license": "📜",
			"credits": "👏",
			"overview": "📋",
			"table of contents": "📋",
			"changelog": "📝",
		}

		result = []
		for line in lines:
			if line.startswith("#") and not any(c in line for c in "📥🚀✨🔧👥📜👏📋📝"):
				# Extract header level and text
				match = re.match(r"(#{1,6})\s+(.*)", line)
				if match:
					level, text = match.groups()
					# Check if any emoji keyword matches
					text_lower = text.lower()
					emoji = None
					for keyword, emoji_char in emoji_map.items():
						if keyword in text_lower:
							emoji = emoji_char
							break
					if emoji and not text.startswith(emoji):
						line = f"{level} {emoji} {text}"
			result.append(line)
		return "\n".join(result)

	@staticmethod
	def _slugify_header(text: str) -> str:
		"""Slugify header text for anchors."""
		slug = re.sub(r"[^a-zA-Z0-9\s-]", "", text).strip().lower()
		slug = re.sub(r"\s+", "-", slug)
		return slug

	def _check_heading_rules(self, repo_path: Path) -> List[ValidationIssue]:
		"""Validate heading constraints and Table of Content presence."""
		issues: List[ValidationIssue] = []
		for md_file in repo_path.rglob("*.md"):
			if any(part in {".git", ".template"} or "egg-info" in part for part in md_file.parts):
				continue
			content = self._read_file(md_file)
			if not content:
				continue
			tokens = self._parse_markdown(content)
			headers = self._extract_headers(tokens)
			h1_count = sum(1 for _, lvl in headers if lvl == 1)
			if h1_count == 0:
				issues.append(
					ValidationIssue(
						severity="ERROR",
						check_type="HEADERS",
						file_path=str(md_file),
						line_number=None,
						message="Missing level 1 header (exactly one required)",
					),
				)
			elif h1_count > 1:
				issues.append(
					ValidationIssue(
						severity="ERROR",
						check_type="HEADERS",
						file_path=str(md_file),
						line_number=None,
						message=f"Found {h1_count} level 1 headers (only one allowed)",
					),
				)
			# Table of content check
			has_toc = any(
				lvl == 2 and re.match(r"table of content", text, re.IGNORECASE)
				for text, lvl in headers
			)
			if not has_toc:
				issues.append(
					ValidationIssue(
						severity="ERROR",
						check_type="TOC",
						file_path=str(md_file),
						line_number=None,
						message="Missing '## Table of content' before first level 2 header",
					),
				)
			else:
				# Ensure TOC precedes first h2
				first_h2_index = next((i for i, (_, lvl) in enumerate(headers) if lvl == 2), None)
				toc_index = next(
					i for i, (text, lvl) in enumerate(headers)
					if lvl == 2 and re.match(r"table of content", text, re.IGNORECASE)
				)
				if first_h2_index is not None and toc_index is not None and toc_index > first_h2_index:
					issues.append(
						ValidationIssue(
							severity="ERROR",
							check_type="TOC",
							file_path=str(md_file),
							line_number=None,
							message="'## Table of content' must appear before the first level 2 header",
						),
					)
		return issues

	def _ensure_table_of_content(self, md_file: Path, repo_path: Path, content: str) -> str:
		"""Ensure a single H1 and a Table of Content before first H2."""
		lines = content.split("\n")
		# Ensure at least one H1; if missing, synthesize from filename
		h1_indices = [i for i, line in enumerate(lines) if re.match(r"^#\s+", line)]
		if not h1_indices:
			title = md_file.stem.replace("_", " ").replace("-", " ").strip().title() or "Title"
			lines = [f"# {title}", ""] + lines
			h1_indices = [0]
		# Enforce single H1: keep first, demote others to H2
		if len(h1_indices) > 1:
			first = h1_indices[0]
			for idx in h1_indices[1:]:
				lines[idx] = re.sub(r"^#", "##", lines[idx], count=1)

		# Recompute headers
		rebuilt = "\n".join(lines)
		tokens = self._parse_markdown(rebuilt)
		headers = [(text, lvl) for text, lvl in self._extract_headers(tokens) if lvl >= 2]

		# Remove existing TOC block if present
		start_toc = None
		end_toc = None
		for i, line in enumerate(lines):
			if re.match(r"^##\s+table of content", line, re.IGNORECASE):
				start_toc = i
				j = i + 1
				while j < len(lines) and not re.match(r"^##\s+|^#\s+", lines[j]):
					j += 1
				end_toc = j
				break
		if start_toc is not None and end_toc is not None:
			lines = lines[:start_toc] + lines[end_toc:]

		# Build TOC entries
		toc_lines = ["## Table of content", ""]
		for text, lvl in headers:
			slug = self._slugify_header(text)
			indent = "  " * (lvl - 2)
			toc_lines.append(f"{indent}- [{text}](#{slug})")
		toc_lines.append("")

		# Find insertion point: after first H1 line
		first_h1_idx = next((i for i, line in enumerate(lines) if re.match(r"^#\s+", line)), None)
		insert_at = first_h1_idx + 1 if first_h1_idx is not None else 0
		# Ensure blank line after H1
		while insert_at < len(lines) and lines[insert_at].strip():
			insert_at += 1
		if insert_at >= len(lines):
			lines.extend([""] + toc_lines)
		else:
			lines = lines[:insert_at] + [""] + toc_lines + lines[insert_at:]

		return "\n".join(lines)

	def _check_markdown_spacing(self, repo_path: Path) -> List[ValidationIssue]:
		"""Check markdown spacing (blank lines around lists and headings)."""
		issues: List[ValidationIssue] = []
		list_pattern = re.compile(r"^(\s*)([-*+]\s+|\d+\.\s+)")
		for md_file in repo_path.rglob("*.md"):
			if any(part in {".git", ".template"} or "egg-info" in part for part in md_file.parts):
				continue
			text = self._read_file(md_file)
			if text is None:
				continue
			lines = text.split("\n")
			in_list = False
			list_start = 0
			for idx, line in enumerate(lines):
				is_list = bool(list_pattern.match(line))
				if is_list and not in_list:
					in_list = True
					list_start = idx
				elif not is_list and in_list:
					# list ended at idx-1
					block_end = idx - 1
					if list_start > 0 and lines[list_start-1].strip() != "":
						issues.append(
							ValidationIssue(
								severity="WARNING",
								check_type="MARKDOWN",
								file_path=str(md_file),
								line_number=list_start+1,
								message="MD032/blanks-around-lists: need blank line before list",
							),
						)
					if idx < len(lines) and lines[idx].strip() != "":
						issues.append(
							ValidationIssue(
								severity="WARNING",
								check_type="MARKDOWN",
								file_path=str(md_file),
								line_number=block_end+1,
								message="MD032/blanks-around-lists: need blank line after list",
							),
						)
					in_list = False

				# Heading spacing
				if re.match(r"^#{1,6}\s+", line):
					if idx > 0 and lines[idx-1].strip() != "":
						issues.append(
							ValidationIssue(
								severity="WARNING",
								check_type="MARKDOWN",
								file_path=str(md_file),
								line_number=idx+1,
								message="Missing blank line before heading",
							),
						)
					if idx+1 < len(lines) and lines[idx+1].strip() != "":
						issues.append(
							ValidationIssue(
								severity="WARNING",
								check_type="MARKDOWN",
								file_path=str(md_file),
								line_number=idx+1,
								message="Missing blank line after heading",
							),
						)

			# If file ended inside a list block
			if in_list:
				if list_start > 0 and lines[list_start-1].strip() != "":
					issues.append(
						ValidationIssue(
							severity="WARNING",
							check_type="MARKDOWN",
							file_path=str(md_file),
							line_number=list_start+1,
							message="MD032/blanks-around-lists: need blank line before list",
						),
					)
				# after list at EOF is fine
		return issues

	@staticmethod
	def _fix_markdown_spacing(content: str) -> str:
		"""Auto-fix blank lines around headings and list blocks."""
		lines = content.split("\n")
		output: List[str] = []
		list_pattern = re.compile(r"^(\s*)([-*+]\s+|\d+\.\s+)")
		n = len(lines)
		i = 0
		while i < n:
			line = lines[i]
			is_heading = bool(re.match(r"^#{1,6}\s+", line))
			is_list = bool(list_pattern.match(line))

			if is_list:
				# list block start
				if output and output[-1].strip() != "":
					output.append("")
				# collect block
				while i < n and list_pattern.match(lines[i]):
					output.append(lines[i])
					i += 1
				# blank after block if next nonblank content
				if i < n and lines[i].strip() != "":
					output.append("")
				continue

			if is_heading:
				if output and output[-1].strip() != "":
					output.append("")
				output.append(line)
				if i+1 < n and lines[i+1].strip() != "":
					output.append("")
				i += 1
				continue

			# default line
			output.append(line)
			i += 1

		return "\n".join(output)

	@staticmethod
	def _print_report(result: ValidationResult, repo_path: Path) -> None:
		"""Print validation issues grouped by file."""
		if not result.issues:
			console.print("[bold green]No issues found[/bold green]")
			return

		# Group issues by file
		issues_by_file: Dict[str, List[ValidationIssue]] = {}
		for issue in result.issues:
			key = issue.file_path or "(unknown)"
			issues_by_file.setdefault(key, []).append(issue)

		# Stable order: sort by relative path, then severity
		first = True
		for file_path in sorted(issues_by_file.keys()):
			try:
				rel_path = Path(file_path).relative_to(repo_path)
			except ValueError:
				rel_path = Path(file_path)

			table = Table(title=str(rel_path), show_lines=False)
			table.add_column("Severity", style="bold")
			table.add_column("Type", style="cyan")
			table.add_column("Line", style="magenta")
			table.add_column("Message", style="white")

			for issue in sorted(
				issues_by_file[file_path],
				key=lambda i: (i.line_number or 0, i.severity, i.check_type, i.message),
			):
				table.add_row(
					issue.severity,
					issue.check_type,
					str(issue.line_number) if issue.line_number else "-",
					issue.message,
				)

			if not first:
				console.print()
				console.rule("[dim]next file[/dim]", style="cyan")
			console.print(table)
			first = False

		# Summary line
		console.print(
			f"Errors: {result.total_errors} | Warnings: {result.total_warnings}",
			style="bold yellow" if result.total_errors == 0 else "bold red",
		)


docs = Docs(
	name="docs",
	invoke_without_command=True,
	no_args_is_help=True,
)
