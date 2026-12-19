from src.common import dates, http
from src.common.endoflife import AutoConfig, ProductFrontmatter
from src.common.http import FIREFOX_USER_AGENT
from src.common.releasedata import ProductData

"""Fetch Java versions from https://www.java.com/releases/.

This script is using requests-html because the page needs JavaScript to render correctly."""

def update(_product: ProductFrontmatter, config: AutoConfig) -> None:
    with ProductData(config.product) as product_data:
        soup = http.fetch_html(config.url, user_agent=FIREFOX_USER_AGENT)

        previous_date = None
        for row in soup.select('#released tr'):
            version_cell = row.select_one('td.anchor')
            if version_cell:
                date_str = row.select('td, th')[1].text
                date = dates.parse_date(date_str) if date_str else previous_date
                versions = [version_cell['id']]
                versions.extend(span['id'] for span in row.select('span[id]'))
                for version in dict.fromkeys(versions):
                    product_data.declare_version(version, date)
                previous_date = date

        product_data.remove_version('1.0_alpha')  # the only version we don't want, a regex is not needed
