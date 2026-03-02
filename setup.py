from setuptools import find_packages, setup

setup(
    name="changelog-ai",
    version="0.1.0",
    description="Generate structured changelog markdown from git commits.",
    package_dir={"": "src"},
    packages=find_packages(where="src"),
    entry_points={
        "console_scripts": [
            "changelog-ai=changelog_ai.cli:main",
        ]
    },
)
