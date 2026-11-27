"""Restore the checksum-pinned, self-contained CityCode lightweight Pages site."""
import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil
import tarfile
import tempfile
import urllib.request

def restore(metadata, output):
    with tempfile.TemporaryDirectory() as tmp:
        archive = Path(tmp) / "site.tar.gz"
        request = urllib.request.Request(metadata["url"], headers={"User-Agent":"CityCode-Lite-Pages/1"})
        with urllib.request.urlopen(request, timeout=90) as source, archive.open("wb") as dest:
            shutil.copyfileobj(source, dest, 1024*1024)
        if archive.stat().st_size != metadata["archive_bytes"] or hashlib.sha256(archive.read_bytes()).hexdigest() != metadata["sha256"]:
            raise ValueError("Lightweight release archive failed verification")
        output.mkdir()
        total = count = 0
        with tarfile.open(archive, "r:gz") as bundle:
            for item in bundle:
                name = PurePosixPath(item.name)
                if not item.isfile() or name.is_absolute() or ".." in name.parts or "\\" in item.name:
                    raise ValueError("Unexpected archive member")
                total += item.size
                count += 1
                if total > metadata["site_bytes"]: raise ValueError("Unexpected uncompressed size")
                target = output / name
                target.parent.mkdir(exist_ok=True, parents=True)
                with target.open("xb") as dest, bundle.extractfile(item) as src: shutil.copyfileobj(src, dest)
        if total != metadata["site_bytes"] or count != metadata["files"]:
            raise ValueError("Incomplete lightweight site")
        scene = json.loads((output/"city/scene.json").read_bytes())
        if scene["revision"] != metadata["scene_revision"] or not (output/"index.html").is_file():
            raise ValueError("Unexpected site or scene revision")

if __name__ == "__main__":
    restore(json.loads(Path("site-release.json").read_text()), Path("_site"))
