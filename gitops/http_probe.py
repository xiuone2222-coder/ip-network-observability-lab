from urllib.error import HTTPError
from urllib.request import ProxyHandler, build_opener


def read_page(url):
    opener = build_opener(ProxyHandler({}))
    with opener.open(url, timeout=5) as response:
        if response.status != 200:
            raise RuntimeError(f"HTTP status was {response.status}")
        return response.read().decode("utf-8").strip()


def read_status(url):
    opener = build_opener(ProxyHandler({}))
    try:
        with opener.open(url, timeout=5) as response:
            return response.status
    except HTTPError as error:
        return error.code
