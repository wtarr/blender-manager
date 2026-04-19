"""
Fetch the Blender release index and download archives.

The release page is only scraped when the user explicitly requests it
(Browse Online), so we don't hit download.blender.org unnecessarily.
"""

import re
import tarfile
from pathlib import Path

import requests
from bs4 import BeautifulSoup

BASE_URL = "https://download.blender.org/release/"

# Only match Linux x86_64 tarballs, e.g. blender-3.6.19-linux-x64.tar.xz
_LINUX_RE = re.compile(
    r"(blender-(\d+\.\d+(?:\.\d+)?)-linux-x64\.tar\.xz)$", re.IGNORECASE
)


def fetch_available_versions() -> list[dict]:
    """
    Scrape download.blender.org and return a list of available Linux versions.

    Each dict has:
        version   : str   e.g. '3.6.19'
        filename  : str   e.g. 'blender-3.6.19-linux-x64.tar.xz'
        url       : str   full download URL
    """
    resp = requests.get(BASE_URL, timeout=15)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    version_dirs = []
    for a in soup.find_all("a", href=True):
        href = a["href"].strip("/")
        if re.match(r"Blender\d+\.\d+", href):
            version_dirs.append(href)

    results = []
    for vdir in version_dirs:
        dir_url = f"{BASE_URL}{vdir}/"
        try:
            r = requests.get(dir_url, timeout=15)
            r.raise_for_status()
        except requests.RequestException:
            continue
        sub = BeautifulSoup(r.text, "html.parser")
        for a in sub.find_all("a", href=True):
            m = _LINUX_RE.search(a["href"])
            if m:
                results.append(
                    {
                        "version": m.group(2),
                        "filename": m.group(1),
                        "url": f"{dir_url}{m.group(1)}",
                    }
                )

    # Newest first
    results.sort(
        key=lambda x: tuple(int(p) for p in x["version"].split(".")), reverse=True
    )
    return results


def download_and_extract(
    url: str,
    filename: str,
    releases_dir: str,
    progress_callback=None,
    extract_callback=None,
) -> str:
    """
    Download *url* into a temp file in *releases_dir*, extract it,
    remove the archive, and return the path to the extracted directory.

    progress_callback(bytes_downloaded, total_bytes) is called periodically.
    extract_callback() is called once extraction begins.
    """
    dest = Path(releases_dir)
    dest.mkdir(parents=True, exist_ok=True)
    archive_path = dest / filename

    with requests.get(url, stream=True, timeout=60) as r:
        r.raise_for_status()
        total = int(r.headers.get("content-length", 0))
        downloaded = 0
        with archive_path.open("wb") as f:
            for chunk in r.iter_content(chunk_size=1024 * 256):
                f.write(chunk)
                downloaded += len(chunk)
                if progress_callback:
                    progress_callback(downloaded, total)

    # Extract, then remove the archive
    if extract_callback:
        extract_callback()
    with tarfile.open(archive_path) as tf:
        # Determine the top-level directory name before extracting
        top_level = {m.name.split("/")[0] for m in tf.getmembers()}
        tf.extractall(dest)

    archive_path.unlink()

    extracted_name = top_level.pop() if len(top_level) == 1 else filename.replace(".tar.xz", "")
    return str(dest / extracted_name)
