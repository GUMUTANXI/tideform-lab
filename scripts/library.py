"""Rebuild the two featured renders directly from the supplied designs."""

from studio.latent import infer
from studio.material import PALETTES, still
from studio.rights import CONFIG, DATA
from studio.vision import encode


def main():
    for item in CONFIG["origins"][:2]:
        kind = item["kind"]
        image = still(infer(item["prompt"], item["seed"]), PALETTES[item["palette"]][1], kind)
        (DATA.parent / "web" / "img" / (kind + ".jpg")).write_bytes(encode(image, "JPEG"))


if __name__ == "__main__":
    main()
