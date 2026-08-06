"""
Maps a purstech tool slug -> its video recipe module.

Each tool's video is a bespoke, hand-authored scene. The worker can
auto-render any tool that HAS a recipe here. Adding a new tool to the
daily rotation means adding a recipe file, then one line below.
"""

from recipes import diff_checker

RECIPES = {
    "diff-checker": diff_checker,
    # "compound-interest-calculator": compound_interest,   # add recipe file, then uncomment
    # "markdown-editor": markdown_editor,
}


def get(slug):
    if slug not in RECIPES:
        raise SystemExit(
            f"No recipe for '{slug}'.\n"
            f"Available: {', '.join(sorted(RECIPES)) or '(none)'}\n"
            f"Add recipes/<name>.py and register it in registry.py."
        )
    return RECIPES[slug]


def available():
    return sorted(RECIPES)
