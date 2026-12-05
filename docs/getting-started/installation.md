---
title: How to Install
description: Learn how to install Browserist using pip, uv, or Homebrew. Quick installation guide and step-by-step instructions.
tags:
    - Installation
    - Selenium
    - PyPI
    - uv
    - Homebrew
---

# How to Install Browserist
## Prerequisites
To run Browserist, you need:

* [Python 3.11 or higher](https://www.python.org)
* Linux, macOS, or Windows operating system
* [Relevant browser and driver](recommended-drivers.md)

!!! info
    Default browser driver is [Chrome](install-browsers-and-drivers/chrome.md), except for Windows where [Edge](install-browsers-and-drivers/edge.md) is the default browser.

    Optional browsers: [Firefox](install-browsers-and-drivers/firefox.md), Safari, Internet Explorer.

## Using Package Managers
Assuming that Python is installed already, you can install Browserist with any of the following package managers: pip, uv, or Homebrew.

### PyPI
For [PyPI](https://pypi.org/project/browserist/), execute this command in the terminal:

```shell title=""
pip install browserist
```

Keep the package up to date with this command:

```shell title=""
pip install --upgrade browserist
```

### uv
If you use the [uv](https://docs.astral.sh/uv/) package and project manager, execute this command in the terminal to add Browserist as a dependency to your project. This requires a uv project. If you don't have one yet, create it with `uv init` first:

```shell title=""
uv add browserist
```

Then run your scripts in the project environment:

```shell title=""
uv run python script.py
```

Keep the package up to date with this command:

```shell title=""
uv sync --upgrade-package browserist
```

Alternatively, install Browserist directly into the current virtual environment without updating the project's dependencies:

```shell title=""
uv pip install browserist
```

### Homebrew
If you already have installed the [Homebrew](https://brew.sh) package manager for Mac and Linux, execute this terminal command to tap and install Browserist:

```shell title=""
brew tap jakob-bagterp/browserist
brew install browserist
```

Homebrew installs Browserist for its own Python 3.11, so run your scripts with Homebrew's `python3.11`:

```shell title=""
"$(brew --prefix python@3.11)/bin/python3.11" script.py
```

Use the same commands to keep the package up to date with Homebrew.
