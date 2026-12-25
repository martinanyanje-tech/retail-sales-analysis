"""Download the attributed UCI Online Retail source to the local data folder."""
from pathlib import Path
import shutil
import tempfile
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parent
URL = "https://archive.ics.uci.edu/static/public/352/online+retail.zip"


def main():
    target = ROOT / "data/Online Retail.xlsx"
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryFile() as archive:
        with urllib.request.urlopen(URL, timeout=120) as response:
            shutil.copyfileobj(response, archive)
        archive.seek(0)
        with zipfile.ZipFile(archive) as source:
            matches = [name for name in source.namelist()
                       if Path(name).name.lower() == "online retail.xlsx"]
            if len(matches) != 1:
                raise ValueError("Expected one Online Retail.xlsx in the UCI archive")
            with source.open(matches[0]) as incoming, target.open("wb") as outgoing:
                shutil.copyfileobj(incoming, outgoing)
    print(target)


if __name__ == "__main__":
    main()
