---
title: Get Started with Web Scraping in 3 Easy Steps
description: Quick guide to installing and using Browserist for web scraping and browser automation in Python, so you can run your first script within minutes. Includes code examples.
tags:
    - Automation
    - Tutorial
    - Installation
    - Chrome
    - PyPI
    - uv
---

# Get Started in 3 Easy Steps 🚀
Ready to try the easy way to do web scraping and browser automation with Python? Let's get started:

## 1. Install Browserist Package
Assuming that [Python](https://www.python.org/) is already installed, execute this command in the terminal to install the Browserist package:

=== "pip"

    ```shell title=""
    pip install browserist
    ```

=== "uv"

    Requires a uv project. If you don't have one yet, create it with `uv init` first. Then run your scripts in the project environment with `uv run python script.py`.

    ```shell title=""
    uv add browserist
    ```

=== "brew"

    Homebrew is available for macOS and Linux. It installs the package for its own Python 3.11, so run your scripts with `"$(brew --prefix python@3.11)/bin/python3.11" script.py`.

    ```shell title=""
    brew tap jakob-bagterp/browserist
    brew install browserist
    ```

Find more details in the [installation guide](installation.md).

## 2. Install Browser Driver
Assuming that [Chrome](https://www.google.com/chrome/) is already installed, you also need a driver that automates the browser. Google provides a guide on how to [install and download the ChromeDriver for Chrome](https://developer.chrome.com/docs/chromedriver/).

## 3. First Script
You're now ready to go:

```python linenums="1"
from browserist import Browser

with Browser() as browser:
    browser.open.url("https://example.com")
    browser.wait.seconds(5)
```

## Next Steps
Find more tips for [installation of Browserist](installation.md) or [installation of other browser types](recommended-drivers.md).

Find more in-depth information in the [user guide](../user-guide/index.md) section.

For advanced users, learn how to optimise performance:

* [Headless mode](../performance/headless.md)
* [Disable images](../performance/disable-images.md)
* [Run multiple browsers in parallel](../performance/parallelization/results-summary.md)

## Support the Project
If you have already downloaded and tried the package – maybe even used it in a production environment – perhaps you would like to support its development?

!!! tip "Become a Sponsor"
    If you find this project helpful, please consider supporting its development. Your donations will help keep it alive and growing. Every contribution makes a difference, whether you buy a coffee or support with a monthly donation. Find your tier here:

    [Donate on GitHub Sponsors](https://github.com/sponsors/jakob-bagterp){ .md-button .md-button--primary }

    Thank you for your support! 🙌
