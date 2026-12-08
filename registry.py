"""
Maps a purstech tool slug -> its video recipe module.

Each tool's video is a bespoke, hand-authored scene. The worker can
auto-render any tool that HAS a recipe here. Adding a new tool to the
daily rotation means adding a recipe file, then one line below.
"""

from recipes import compound_interest, diff_checker, markdown_editor, purstech_launch

RECIPES = {
    "diff-checker": diff_checker,
    "compound-interest-calculator": compound_interest,
    "markdown-editor": markdown_editor,
    "purstech-launch": purstech_launch,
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
