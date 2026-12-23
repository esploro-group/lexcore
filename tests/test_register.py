"""Check the hand-written jurisdiction register without changing its source data."""

import yaml

from .conftest import REPO

DOMAINS = {
    "ai",
    "outsourcing",
    "resilience",
    "data",
    "consumer",
    "securities",
    "crypto",
    "aml",
    "accountability",
}

# Existing references use au- for the African Union as well as Australia.
ID_PREFIXES = {"au-union": "au"}

# These official links predate the HTTPS rule. Pin the URL as well as the id so
# a replacement link must use HTTPS, even on one of these instruments.
HTTP_URLS = {
    "cn-securities-law": "http://www.npc.gov.cn/npc///c2/c30834/201912/t20191231_304436.html",
    "cn-pipl": "http://www.npc.gov.cn/npc/c2/c30834/202108/t20210820_313088.html",
    "cn-aml-law": "http://www.npc.gov.cn/npc/c2/c30834/202411/t20241108_440887.html",
    "cn-dsl": "http://www.npc.gov.cn/",
    "cn-cdd-measures": "http://www.pbc.gov.cn/",
    "ru-39-fz": "http://pravo.gov.ru/",
    "ru-115-fz": "http://pravo.gov.ru/",
    "ru-152-fz": "http://pravo.gov.ru/",
    "ru-259-fz": "http://pravo.gov.ru/",
    "ru-38-fz-art28": "http://pravo.gov.ru/",
    "ru-decree-490": "http://pravo.gov.ru/",
}


def load_instruments(path):
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert isinstance(data, dict), f"{path.name}: expected a mapping"
    for field in ("jurisdiction", "code", "text_licence", "instruments"):
        assert field in data, f"{path.name}: missing {field}"
    assert data["code"] == path.stem, f"{path.name}: code must match filename"
    licence = data["text_licence"]
    assert isinstance(licence, dict), f"{path.name}: text_licence must be a mapping"
    assert licence.get("verbatim_storage_ok") in ("yes", "no", "unclear"), (
        f"{path.name}: invalid text_licence.verbatim_storage_ok"
    )
    assert isinstance(data["instruments"], list), f"{path.name}: instruments must be a list"
    return data["instruments"]


def check_fields(item, where):
    for field in ("title", "domain", "url", "as_at", "formalisation_value", "verified"):
        assert field in item, f"{where}: missing {field}"
    assert item["verified"] in ("opened", "seen", "unverified"), f"{where}: invalid verified"
    assert item["formalisation_value"] in ("high", "medium", "low"), (
        f"{where}: invalid formalisation_value"
    )
    assert isinstance(item["domain"], list), f"{where}: domain must be a list"
    for domain in item["domain"]:
        assert isinstance(domain, str) and domain in DOMAINS, f"{where}: invalid domain {domain!r}"
    url = item["url"]
    assert isinstance(url, str) and (
        url.startswith("https://") or url == HTTP_URLS.get(item["id"])
    ), f"{where}: url must use HTTPS"


def test_register():
    files = sorted((REPO / "register").glob("*.yml"))
    assert files, "no register/*.yml files found"
    seen = {}
    for path in files:
        prefix = ID_PREFIXES.get(path.stem, path.stem) + "-"
        for index, item in enumerate(load_instruments(path)):
            location = f"{path.name}: instruments[{index}]"
            assert isinstance(item, dict), f"{location}: expected a mapping"
            ident = item.get("id")
            assert isinstance(ident, str) and ident, f"{location}: missing or invalid id"
            where = f"{path.name}: {ident}"
            assert ident.startswith(prefix), f"{where}: id must start with {prefix}"
            assert ident not in seen, f"{where}: duplicate id, first in {seen[ident]}"
            seen[ident] = path.name
            check_fields(item, where)
