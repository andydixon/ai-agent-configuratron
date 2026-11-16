"""Include the complete Skillmaster resources, including upstream dot-directories."""
from pathlib import Path

from setuptools import setup

resources = Path(__file__).parent / "parsimony" / "skillmaster"
setup(package_data={"*": ["*.md", "*.json", "py.typed"], "parsimony.skillmaster": [
    p.relative_to(resources).as_posix() for p in resources.rglob("*")
    if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"
]})
