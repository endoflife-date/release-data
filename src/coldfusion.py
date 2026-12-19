import re

from src.common import dates, http
from src.common.endoflife import AutoConfig, ProductFrontmatter
from src.common.releasedata import ProductData

"""Fetches versions from Adobe ColdFusion release notes on helpx.adobe.com."""

RELEASE_DATE_PATTERN = re.compile(r"Release Date[,|:]?\s*([^)]*)\)", re.IGNORECASE)
BUILD_NUMBER_PATTERN = re.compile(r"Build Number:\s*(.*?)\s*$", re.IGNORECASE)

def update(_product: ProductFrontmatter, config: AutoConfig) -> None:
    with ProductData(config.product) as product_data:
        render_js_headless: bool = config.data.get("render_javascript_headless", False)
        user_agent: str = config.data.get("user_agent", http.FIREFOX_USER_AGENT)
        html = http.fetch_html_js(config.url, user_agent=user_agent, headless=render_js_headless)

        release_date = None
        for p in html.select("div.text"):
            version_and_date_str = p.get_text().strip().replace('\xa0', ' ')
            date_match = RELEASE_DATE_PATTERN.search(version_and_date_str)
            if date_match:
                release_date = dates.parse_date(date_match.group(1))

            version_match = BUILD_NUMBER_PATTERN.search(version_and_date_str)
            if version_match and release_date:
                version = version_match.group(1).strip().replace(",", ".").rstrip(".")
                product_data.declare_version(version, release_date)
                release_date = None
