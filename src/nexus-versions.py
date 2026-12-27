"""Match Nexus Repository patch dates to the build numbers in Sonatype's download archive."""

import re

from src.common import dates, http
from src.common.endoflife import AutoConfig, ProductFrontmatter
from src.common.releasedata import ProductData

PATCH_DATE = re.compile(r"([A-Za-z]+)\.?\s+(\d{1,2})\s*,\s*(\d{4})\s*\(\s*(3\.\d+\.\d+)\s*\)")
BUILD = re.compile(r"https://download\.sonatype\.com/nexus/3/nexus-(3\.\d+\.\d+-\d+)-[\w-]+\.(?:tar\.gz|zip)")


def update(_product: ProductFrontmatter, config: AutoConfig) -> None:
    status = http.fetch_html(config.data["status_url"])
    # The dates in a row are not always in release order.
    patch_dates = {
        patch: f"{month} {day} {year}"
        for cell in status.select("table td")
        for month, day, year, patch in PATCH_DATE.findall(cell.get_text(" ", strip=True))
    }

    # Headings can omit the build suffix. Each platform's download link includes it.
    archive = http.fetch_html(config.url)
    builds = {
        match[1]
        for link in archive.select("a[href]")
        if (match := BUILD.fullmatch(link["href"].strip()))
    }

    with ProductData(config.product) as product_data:
        for build in builds:
            patch = build.partition("-")[0]
            if patch in patch_dates:
                product_data.declare_version(build, dates.parse_date(patch_dates[patch]))
