import re
from collections import defaultdict
from urllib.parse import urljoin

from src.common import dates, http
from src.common.endoflife import AutoConfig, ProductFrontmatter
from src.common.releasedata import ProductData

VERSION_DATE_PATTERN = re.compile(r"Splunk Enterprise (?P<version>\d+\.\d+(?:\.\d+)*) was (?:first )?released on (?P<date>\w+\s\d\d?,\s\d{4})\.", re.MULTILINE)


def get_latest_minor_versions(versions: list[str]) -> list[str]:
    # Group versions by major and minor version
    version_groups = defaultdict(list)
    for version in versions:
        version = version.split('.')
        major, minor = map(int, version[:2])
        # Release notes for versions before 7.2 don't contain release information
        if major < 7 or (major == 7 and minor < 2):
            continue
        version_groups['.'.join(version[:2])].append(version)

    # For each group, find the version with the highest patch version
    return ['.'.join(max(version_group, key=lambda v: int(v[2]) if len(v) > 2 else 0))
            for version_group in version_groups.values()]


def update(_product: ProductFrontmatter, config: AutoConfig) -> None:
    with (ProductData(config.product) as product_data):
        user_agent = config.data.get("user_agent", http.FIREFOX_USER_AGENT)
        html = http.fetch_html_js(config.url, user_agent=user_agent)

        version_urls = {
            option.get_text(strip=True): urljoin(config.url, option['value'])
            for option in html.select("select#version-select > option")
            if re.fullmatch(r"\d+\.\d+(?:\.\d+)*", option.get_text(strip=True))
        }
        all_versions = list(version_urls)

        # Each release-note page contains all patch releases for that minor version.
        latest_minor_versions = get_latest_minor_versions(all_versions)
        for version in latest_minor_versions:
            html = http.fetch_html_js(version_urls[version], user_agent=user_agent)
            for (version_str, date_str) in VERSION_DATE_PATTERN.findall(html.text):
                version_str = f"{version_str}.0" if len(version_str.split(".")) == 2 else version_str  # convert x.y to x.y.0
                date = dates.parse_date(date_str)
                product_data.declare_version(version_str, date)
