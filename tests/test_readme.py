import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_readme_pins_the_current_version():
    version = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
    pins = re.findall(r'polyadmin\[fastapi\]==([\w.]+)"', (ROOT / "README.md").read_text())
    assert pins == [version]
