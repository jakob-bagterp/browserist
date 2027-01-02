#!/usr/bin/env bash
# Adds the date of the last change on the default branch to the front matter of each documentation page, so the template in
# docs/assets/overrides/sitemap.xml can use it as the last modified date. Requires the full Git history.
#
# This is the date of the merge rather than of the commit, as the scheduled IndexNow submission only includes pages from the
# last 7 days. Otherwise, a page that is committed before a scheduled run and merged after it would never be submitted.
#
# The script changes the Markdown files, so it's only intended for the workflows.

set -euo pipefail

git ls-files 'docs/*.md' | while read -r page; do
  sources=("$page")

  # The tag index is rendered from the front matter of all pages:
  if grep -q '<!-- material/tags -->' "$page"; then
    sources+=('docs/*.md' ':!docs/README.md')
  fi

  # API pages also change with the docstrings of their modules, e.g. "::: browserist.browser.get.url.__main__.GetUrlDriverMethods" is rendered from src/browserist/browser/get/url/__main__.py:
  while read -r identifier; do
    module="${identifier%.*}"
    source="src/${module//.//}.py"
    if [[ ! -f "$source" ]]; then
      echo "Source file $source of $identifier in $page not found" >&2
      exit 1
    fi
    sources+=("$source")
  done < <(perl -ne 'print "$1\n" if /^::: (\S+)/' "$page")

  lastmod=$(TZ=UTC git log -1 --first-parent --date=format-local:%Y-%m-%d --format=%cd -- "${sources[@]}")
  perl -i -pe '$_ .= "lastmod: '"$lastmod"'\n" if $. == 1 && /^---$/' "$page"
done
