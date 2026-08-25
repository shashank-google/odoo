#!/usr/bin/env python3
"""
Sync Local Issue Markdown Files to GitHub Issues
Repository: shashank-google/odoo

Usage:
  export GITHUB_TOKEN="ghp_your_personal_access_token_here"
  python3 scripts/sync_github_issues.py

Optional arguments:
  --repo OWNER/REPO  (default: shashank-google/odoo)
  --dry-run          (preview issues without creating them)
  --issues-dir DIR   (default: .github/issues)
"""

import os
import sys
import glob
import re
import json
import time
import argparse
import urllib.request
import urllib.error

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

def create_github_issue(repo, token, title, body, labels, dry_run=False):
    if dry_run:
        print(f"  [DRY RUN] Would create issue: {title}")
        print(f"            Labels: {labels}")
        return {"html_url": "(dry-run)", "number": 0}

    url = f"https://api.github.com/repos/{repo}/issues"
    headers = {
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github.v3+json",
        "Content-Type": "application/json",
        "User-Agent": "Odoo-MSSQL-Migration-Sync"
    }

    payload = {
        "title": title,
        "body": body,
        "labels": labels
    }

    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")

    try:
        with urllib.request.urlopen(req) as response:
            if response.status == 201:
                return json.loads(response.read().decode("utf-8"))
            else:
                print(f"  [WARNING] Unexpected response status: {response.status}")
                return None
    except urllib.error.HTTPError as e:
        error_body = e.read().decode("utf-8")
        print(f"  [ERROR] Failed to create issue '{title}': HTTP {e.code} - {error_body}")
        return None
    except Exception as e:
        print(f"  [ERROR] Network error: {e}")
        return None

def main():
    parser = argparse.ArgumentParser(description="Sync Markdown issues to GitHub Issues")
    parser.add_argument("--repo", default=DEFAULT_REPO, help=f"GitHub repository in owner/repo format (default: {DEFAULT_REPO})")
    parser.add_argument("--token", default=os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN"), help="GitHub Personal Access Token (can also be set via GITHUB_TOKEN env var)")
    parser.add_argument("--issues-dir", default=DEFAULT_ISSUES_DIR, help=f"Directory containing issue markdown files (default: {DEFAULT_ISSUES_DIR})")
    parser.add_argument("--dry-run", action="store_true", help="Preview issues to be created without pushing to GitHub")
    args = parser.parse_args()

    if not args.dry_run and not args.token:
        print("\n[ERROR] No GitHub Token provided!")
        print("Please provide a token via the --token argument or set the GITHUB_TOKEN environment variable:")
        print("  export GITHUB_TOKEN=\"ghp_your_token_here\"\n")
        sys.exit(1)

    issue_files = sorted(glob.glob(os.path.join(args.issues_dir, "ISSUE-*.md")))
    if not issue_files:
        print(f"[ERROR] No ISSUE-*.md files found in {args.issues_dir}")
        sys.exit(1)

    print(f"Found {len(issue_files)} issue files in '{args.issues_dir}' for repository '{args.repo}'")
    if args.dry_run:
        print("=== DRY RUN MODE: No actual issues will be created ===")

    created_count = 0
    for i, filepath in enumerate(issue_files, 1):
        issue_data = parse_issue_file(filepath)
        print(f"[{i}/{len(issue_files)}] Syncing: {issue_data['title']} ...")

        result = create_github_issue(
            repo=args.repo,
            token=args.token,
            title=issue_data["title"],
            body=issue_data["body"],
            labels=issue_data["labels"],
            dry_run=args.dry_run
        )

        if result:
            created_count += 1
            if not args.dry_run:
                print(f"  -> Created: {result.get('html_url')}")
                time.sleep(1)

    print(f"\n[DONE] Successfully processed {created_count}/{len(issue_files)} issues.")

if __name__ == "__main__":
    main()
