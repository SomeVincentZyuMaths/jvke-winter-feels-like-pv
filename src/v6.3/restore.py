"""Recover V6.3 render inputs or the encoded master from the private GitHub Release."""
import argparse
from hashlib import file_digest, sha256
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
REPO = "SomeVincentZyuMaths/jvke-winter-feels-like-pv"
MATERIALS = "winter-v6.3-materials.zip"
VIDEO = "JVKE.-.this.is.what.winter.feels.like.V6.3.mp4"
HASHES = {
    MATERIALS: "dce9b963467f78eb0a4183cc51dc35fbfa0cd49f45c3e3a8bf2fe5508b3209a3",
    VIDEO: "b6834a91bb35d38958acb5dfde0932400e22441ec1c36e97b70b9825d92440af",
}


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--video", action="store_true", help="restore the master instead of the inputs")
    args = parser.parse_args()
    name = VIDEO if args.video else MATERIALS
    with TemporaryDirectory() as scratch:
        subprocess.run(["gh", "release", "download", "v6.3", "-R", REPO, "-p", name, "-D", scratch], check=True)
        source = Path(scratch) / name
        if digest(source) != HASHES[name]:
            raise ValueError("Release asset checksum mismatch")
        if args.video:
            target = ROOT / "output/v6.3/JVKE - this is what winter feels like (V6.3).mp4"
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists() and digest(target) != HASHES[name]:
                raise FileExistsError(target)
            if not target.exists():
                shutil.move(source, target)
            print(target)
            return
        with ZipFile(source) as bundle:
            pending = []
            for member in bundle.namelist():
                target = (ROOT / member).resolve()
                if not target.is_relative_to(ROOT):
                    raise ValueError(member)
                if target.exists():
                    if digest(target) != sha256(bundle.read(member)).hexdigest():
                        raise FileExistsError(target)
                else:
                    pending.append(member)
            bundle.extractall(ROOT, pending)
            print(f"Verified {len(bundle.namelist())} input files; restored {len(pending)}.")


if __name__ == "__main__":
    main()
