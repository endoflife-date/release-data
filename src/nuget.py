from src.common import dates, http
from src.common.endoflife import AutoConfig, ProductFrontmatter
from src.common.releasedata import ProductData

"""Fetch versions and their release dates from the NuGet registry (https://www.nuget.org).

The value of the method must be the package ID, for example `Kentico.Xperience.Core`.

Versions are read from the package's registration index, as documented on
https://learn.microsoft.com/en-us/nuget/api/registration-base-url-resource. For packages with many
versions, the index does not contain the versions themselves, only links to pages that must be
fetched separately. Unlisted versions are ignored.
"""

REGISTRATION_URL = "https://api.nuget.org/v3/registration5-gz-semver2/{package_id}/index.json"


def update(_product: ProductFrontmatter, config: AutoConfig) -> None:
    with ProductData(config.product) as product_data:
        index = http.fetch_json(REGISTRATION_URL.format(package_id=config.url.lower()))

        inline_pages = [page for page in index["items"] if "items" in page]
        remote_page_urls = [page["@id"] for page in index["items"] if "items" not in page]
        remote_pages = [response.json() for response in http.fetch_urls(remote_page_urls)]

        for page in inline_pages + remote_pages:
            for leaf in page["items"]:
                entry = leaf["catalogEntry"]
                if not entry.get("listed", True):
                    continue

                if version_match := config.first_match(entry["version"]):
                    version = config.render(version_match)
                    date = dates.parse_datetime(entry["published"])
                    product_data.declare_version(version, date)
