import os
import re

CONFIG_PATH = os.path.join(os.path.dirname(__file__), "..", "app", "config.py")
README_PATH = os.path.join(os.path.dirname(__file__), "..", "README.md")

def bump_version():
    if not os.path.exists(CONFIG_PATH):
        print(f"Error: {CONFIG_PATH} not found.")
        return

    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        content = f.read()

    # Search for app_version: str = "1.5.0"
    match = re.search(r'app_version:\s*str\s*=\s*"(\d+)\.(\d+)\.(\d+)"', content)
    if match:
        major, minor, patch = match.groups()
        new_patch = int(patch) + 1
        old_version_str = f'"{major}.{minor}.{patch}"'
        new_version_str = f'"{major}.{minor}.{new_patch}"'
        
        # Replace the specific line
        pattern = f'app_version:\\s*str\\s*=\\s*{old_version_str}'
        replacement = f'app_version: str = {new_version_str}'
        new_content = re.sub(pattern, replacement, content)
        
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            f.write(new_content)
        
        print(f"Version bumped: v{major}.{minor}.{patch} -> v{major}.{minor}.{new_patch}")

        if os.path.exists(README_PATH):
            with open(README_PATH, "r", encoding="utf-8") as f:
                readme_content = f.read()
            new_readme = re.sub(
                r'version-\d+\.\d+\.\d+',
                f'version-{major}.{minor}.{new_patch}',
                readme_content,
                count=1,
            )
            if new_readme != readme_content:
                with open(README_PATH, "w", encoding="utf-8") as f:
                    f.write(new_readme)
                print(f"README badge updated: v{major}.{minor}.{new_patch}")
    else:
        print("Could not find app_version in config.py")

if __name__ == "__main__":
    bump_version()
