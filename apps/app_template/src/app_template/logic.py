#!/usr/bin/env python3
"""Business logic for App Generator - Creates new app templates"""

import os
import re
from pathlib import Path
from typing import Tuple, List, Optional
from urllib.parse import urlparse


def validate_app_name(name: str) -> Tuple[bool, str]:
    """
    Validate and normalize application name.

    Args:
        name: User-provided app name

    Returns:
        Tuple of (is_valid, normalized_name_or_error)
    """
    if not name or not name.strip():
        return (False, "App name cannot be empty")

    # Strip whitespace and convert to lowercase
    name = name.strip().lower()

    # Replace spaces with underscores
    name = name.replace(' ', '_')

    # Remove invalid characters (keep alphanumeric and underscores)
    name = re.sub(r'[^a-z0-9_]', '', name)

    if not name:
        return (False, "App name contains no valid characters")

    if name.startswith('_') or name.endswith('_'):
        return (False, "App name cannot start or end with underscore")

    if '__' in name:
        return (False, "App name cannot contain consecutive underscores")

    if len(name) < 2:
        return (False, "App name must be at least 2 characters")

    if len(name) > 50:
        return (False, "App name must be less than 50 characters")

    return (True, name)


def validate_description(description: str) -> Tuple[bool, str]:
    """
    Validate app description input.

    Args:
        description: User-provided description

    Returns:
        Tuple of (is_valid, normalized_description_or_error)
    """
    if not description or not description.strip():
        return (False, "Description is required")

    desc = description.strip()

    # Limit length
    if len(desc) > 500:
        return (False, "Description must be less than 500 characters")

    return (True, desc)


def validate_category(category: str) -> Tuple[bool, str]:
    """
    Validate category input.

    Args:
        category: User-provided category

    Returns:
        Tuple of (is_valid, normalized_category_or_error)
    """
    if not category or not category.strip():
        return (False, "Category is required")

    category = category.strip().lower()

    # Accept any alphanumeric category with underscores
    if not re.match(r'^[a-z_]+$', category):
        return (False, "Category must contain only letters, numbers, and underscores")

    return (True, category)


def parse_tags(tags_string: str) -> List[str]:
    """
    Parse comma-separated tags string into list.

    Args:
        tags_string: Comma-separated tags

    Returns:
        List of cleaned tag strings
    """
    if not tags_string or not tags_string.strip():
        return []

    tags = []
    for tag in tags_string.split(','):
        tag = tag.strip().lower()
        if tag:
            # Clean tag name
            tag = re.sub(r'[^a-z0-9_-]', '', tag)
            tags.append(tag)

    return tags


def validate_icon_url(url: str) -> Tuple[bool, str, Optional[str]]:
    """
    Validate icon URL if provided.

    Args:
        url: URL to download icon from (optional)

    Returns:
        Tuple of (is_valid, message, error_code_or_none)
    """
    if not url or not url.strip():
        return (True, "No icon URL provided", None)

    url = url.strip()

    # Check if valid HTTP/HTTPS URL
    try:
        parsed = urlparse(url)
        if parsed.scheme not in ['http', 'https']:
            return (False, "URL must start with http:// or https://", "INVALID_SCHEME")

        if not parsed.netloc:
            return (False, "Invalid URL format", "INVALID_FORMAT")

        return (True, "URL is valid", None)

    except Exception as e:
        return (False, f"Error validating URL: {str(e)}", "URL_ERROR")


def download_icon(url: str, output_path: str) -> Tuple[bool, str]:
    """
    Download icon from URL.

    Args:
        url: Icon URL
        output_path: Where to save the icon

    Returns:
        Tuple of (success, error_message)
    """
    try:
        import urllib.request

        # Set timeout and user agent
        req = urllib.request.Request(
            url,
            headers={'User-Agent': 'Mozilla/5.0'}
        )

        with urllib.request.urlopen(req, timeout=30) as response:
            # Read content
            content = response.read()

            # Validate it's an image (basic check)
            if len(content) < 1024:
                return (False, "Downloaded file is too small to be an image")

            # Write to file
            with open(output_path, 'wb') as f:
                f.write(content)

            return (True, "")

    except urllib.error.HTTPError as e:
        return (False, f"HTTP error {e.code}: {e.reason}")
    except urllib.error.URLError as e:
        return (False, f"URL error: {str(e.reason)}")
    except TimeoutError:
        return (False, "Download timed out")
    except Exception as e:
        return (False, f"Download failed: {str(e)}")


def find_apps_dir() -> Optional[Path]:
    """The apps/ folder of the Automatall checkout new apps go into.

    AUTOMATALL_APPS_DIR wins; otherwise look upwards from this file (editable
    installs live in the checkout) and from the working directory.
    """
    env = os.environ.get("AUTOMATALL_APPS_DIR")
    if env:
        return Path(env).expanduser()
    for start in (Path(__file__).resolve(), Path.cwd().resolve()):
        for folder in (start, *start.parents):
            if (folder / "catalog.yaml").is_file() and (folder / "apps").is_dir():
                return folder / "apps"
    return None


def _quote(text: str) -> str:
    """Double-quoted string, valid in both YAML and TOML."""
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def generate_app_yaml(name: str, description: str, category: str, tags: List[str]) -> str:
    """app.yaml: what the Automatall manager shows and checks."""
    return f"""# Automatall catalog entry. Package name, version, Python deps and the command
# come from pyproject.toml; this file holds what the manager shows and checks.
name: {_quote(name.replace('_', ' ').title())}
description: {_quote(description)}
category: {category}
tags: [{', '.join(tags)}]
icon: icon.png
# Presets are defined in automatall/system_deps.yaml
system_dependencies:
  - pygobject-build
  - gtk3
"""


def generate_pyproject(name: str, description: str) -> str:
    """pyproject.toml: the app as an installable package with one command."""
    command = name.replace("_", "-")
    return f"""[project]
name = "automatall-{command}"
version = "0.1.0"
description = {_quote(description)}
requires-python = ">=3.10"
dependencies = [
    "pygobject>=3.50",
]

[project.gui-scripts]
{command} = "{name}.app:main"

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["src/{name}"]
"""


APP_SKELETON = '''"""{title}: {description}"""
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk

from . import logic


class MainWindow(Gtk.Window):
    def __init__(self):
        super().__init__(title="{title}")
        self.set_default_size(420, 240)
        self.set_border_width(15)
        self.add(Gtk.Label(label=logic.greeting()))


def main():
    window = MainWindow()
    window.connect("destroy", Gtk.main_quit)
    window.show_all()
    Gtk.main()


if __name__ == "__main__":
    main()
'''

LOGIC_SKELETON = '''"""Business logic for {title}: keep it free of GUI code so it is easy to test."""


def greeting() -> str:
    return "{title} is ready to be built."
'''

TEST_SKELETON = '''import unittest

from {name}.logic import greeting


class TestLogic(unittest.TestCase):
    def test_greeting(self):
        self.assertIn("{title}", greeting())


if __name__ == "__main__":
    unittest.main()
'''


def create_app_structure(
        base_apps_dir: str,
        app_name: str,
        description: str,
        category: str,
        tags: List[str],
        icon_url: Optional[str] = None
) -> Tuple[bool, str, str]:
    """
    Create a new app folder that the Automatall manager can install:

        <app_name>/app.yaml, pyproject.toml, icon.png
        <app_name>/src/<app_name>/__init__.py, app.py, logic.py
        <app_name>/tests/test_<app_name>.py

    Returns:
        Tuple of (success, message, app_path_or_error)
    """
    app_dir = Path(base_apps_dir) / app_name
    package_dir = app_dir / "src" / app_name

    if app_dir.exists():
        return (False, f"App already exists: {app_name}", "")

    try:
        package_dir.mkdir(parents=True)
        (app_dir / "tests").mkdir()
    except PermissionError:
        return (False, f"Permission denied creating: {app_dir}", "")
    except Exception as e:
        return (False, f"Failed to create directory: {str(e)}", "")

    title = app_name.replace("_", " ").title()
    fields = {"name": app_name, "title": title, "description": description.replace('"', "'")}
    files = {
        app_dir / "app.yaml": generate_app_yaml(app_name, description, category, tags),
        app_dir / "pyproject.toml": generate_pyproject(app_name, description),
        package_dir / "__init__.py": "",
        package_dir / "app.py": APP_SKELETON.format(**fields),
        package_dir / "logic.py": LOGIC_SKELETON.format(**fields),
        app_dir / "tests" / f"test_{app_name}.py": TEST_SKELETON.format(**fields),
    }
    for path, content in files.items():
        try:
            path.write_text(content)
        except Exception as e:
            return (False, f"Failed to write {path.name}: {str(e)}", "")

    default_icon = app_dir / "icon.png"
    if icon_url:
        success, error = download_icon(icon_url, str(default_icon))
        if success:
            icon_msg = "✓ Icon downloaded from URL"
        else:
            create_default_icon(str(default_icon))
            icon_msg = f"⚠ Icon download failed ({error}), placeholder created"
    else:
        create_default_icon(str(default_icon))
        icon_msg = "✓ Default icon created"

    return (True, f"App template created successfully!\n{icon_msg}", str(app_dir))


def create_default_icon(icon_path: str) -> bool:
    """
    Create a simple default PNG icon (32x32 purple square).
    """
    try:
        # Try using Pillow if available (simplest)
        from PIL import Image
        img = Image.new('RGB', (32, 32), color=(109, 76, 255))  # Purple #6d4aff
        img.save(icon_path)
        return True
    except ImportError:
        # Fallback: create simple placeholder text file
        txt_path = icon_path.replace('.png', '.txt')
        with open(txt_path, 'w') as f:
            f.write("Add your icon.png here\nPurple #6d4aff recommended\nSize: 32x32 or larger")
        return False