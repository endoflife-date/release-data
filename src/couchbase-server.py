import logging

from bs4 import BeautifulSoup

from src.common import dates, http
from src.common.endoflife import AutoConfig, ProductFrontmatter
from src.common.releasedata import ProductData

"""Fetches versions from release notes of each minor version on docs.couchbase.com."""

def update(_product: ProductFrontmatter, config: AutoConfig) -> None:
    with ProductData(config.product) as product_data:
        html = http.fetch_html(f"{config.url}/current/release-notes/relnotes.html")

        version_list = html.select_one(".version_list")
        if version_list is None:
            version_template = html.find("template", id="page-versions")
            version_list = version_template.select_one(".version_list") if version_template else None
        if version_list is None:
            message = "could not find the version selector on the release notes page"
            raise ValueError(message)

        minor_versions = [option["value"] for option in version_list.select("option")]
        minor_version_urls = [f"{config.url}/{minor}/release-notes/relnotes.html" for minor in minor_versions]

        for minor_version in http.fetch_urls(minor_version_urls):
            minor_version_soup = BeautifulSoup(minor_version.text, features="html5lib")

            for title in minor_version_soup.select("h2"):
                if not (match := config.first_match(title.get_text().strip())):
                    logging.info(f"Skipping {title}, does not match any regex")
                    continue

                version = match["version"]
                version = f"{version}.0" if len(version.split(".")) == 2 else version
                date = dates.parse_month_year_date(match['date']).replace(day=1)
                product_data.declare_version(version, date)
