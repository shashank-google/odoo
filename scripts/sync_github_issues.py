#!/usr/bin/env python3
"""
Sync Local Issue Markdown Files to GitHub Issues via GitHub CLI (`gh api`)
Repository: shashank-google/odoo
"""

import os
import sys
import glob
import re
import json
import time
import argparse
import subprocess

DEFAULT_REPO = "shashank-google/odoo"
DEFAULT_ISSUES_DIR = ".github/issues"

def parse_issue_file(filepath):
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    # Extract title from the first header
    title_match = re.search(r"^#\s+(.+)$", content, re.MULTILINE)
    title = title_match.group(1).strip() if title_match else os.path.basename(filepath)

    # Extract labels from table if present
    labels = []
    labels_match = re.search(r"\*\*Labels\*\*\s*\|\s*`([^`]+)`", content)
    if labels_match:
        raw_labels = labels_match.group(1).split(",")
        labels = [l.strip() for l in raw_labels if l.strip()]

    # Clean body for GitHub Issue
    body = content.replace("file:///Users/agarwalsh/git/odoo/", "")

    return {
        "title": title,
        "body": body,
        "labels": labels,
        "filepath": filepath
    }

def create_github_issue(repo, title, body, labels, dry_run=False):
    if dry_run:
        print(f"  [DRY RUN] Would create: {title}")
        return {"html_url": "(dry-run)", "number": 0}

    payload = {
        "title": title,
        "body": body,
        "labels": labels
    }

    try:
        proc = subprocess.run(
            ["gh", "api", f"repos/{repo}/issues", "--input", "-"],
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            check=False
        )

        if proc.returncode == 0 and proc.stdout.strip():
            return json.loads(proc.stdout)
        else:
            print(f"\n  [ERROR] Failed: {proc.stderr.strip()}")
            return None
    except Exception as e:
        print(f"\n  [ERROR] Execution failed: {e}")
        return None

def main():
    parser = argparse.ArgumentParser(description="Sync Markdown issues to GitHub Issues")
    parser.add_argument("--repo", default=DEFAULT_REPO, help=f"GitHub repository in owner/repo format (default: {DEFAULT_REPO})")
    parser.add_argument("--issues-dir", default=DEFAULT_ISSUES_DIR, help=f"Directory containing issue markdown files (default: {DEFAULT_ISSUES_DIR})")
    parser.add_argument("--dry-run", action="store_true", help="Preview issues without creating them")
    args = parser.parse_args()

    issue_files = sorted(glob.glob(os.path.join(args.issues_dir, "ISSUE-*.md")))
    if not issue_files:
        print(f"[ERROR] No ISSUE-*.md files found in {args.issues_dir}")
        sys.exit(1)

    print(f"Found {len(issue_files)} issue files in '{args.issues_dir}' for repository '{args.repo}'")
    if args.dry_run:
        print("=== DRY RUN MODE: No actual issues will be created ===")

    created_issues = []
    for i, filepath in enumerate(issue_files, 1):
        issue_data = parse_issue_file(filepath)
        print(f"[{i:02d}/{len(issue_files)}] Creating: {issue_data['title']} ...", end=" ", flush=True)

        result = create_github_issue(
            repo=args.repo,
            title=issue_data["title"],
            body=issue_data["body"],
            labels=issue_data["labels"],
            dry_run=args.dry_run
        )

        if result:
            url = result.get("html_url")
            num = result.get("number")
            print(f"-> #{num} ({url})")
            created_issues.append((num, issue_data["title"], url))
            if not args.dry_run:
                time.sleep(0.5)
        else:
            print("-> FAILED")

    print(f"\n[SUCCESS] Successfully synced {len(created_issues)}/{len(issue_files)} issues to GitHub repository '{args.repo}'!")

if __name__ == "__main__":
    main()
