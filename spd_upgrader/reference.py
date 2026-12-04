"""Exact known-good reference pair; no general ADS decoder is implied."""
from hashlib import sha256
from pathlib import Path

ADS_SHA256 = "ff6d5748d3d552da14fb9a9188344da07f448bc38a8be15d720b0b8af4cd9c50"
IMAGE_SHA256 = "22e27274e9c8984c4759a321ca0ff5a49ea0c28922750bc2ecd119359aebcb37"
IMAGE_SIZE = 610304
TARGET_VERSION = "1.01.01.02.07R2"


def load_reference(ads_path, image_path):
    ads = Path(ads_path).read_bytes()
    image = Path(image_path).read_bytes()
    if len(ads) != 609348 or sha256(ads).hexdigest() != ADS_SHA256:
        raise ValueError("ADS is not the verified reference file")
    validate_image(image)
    return image


def validate_image(image):
    if len(image) != IMAGE_SIZE or sha256(image).hexdigest() != IMAGE_SHA256:
        raise ValueError("decoded image is not the verified reference firmware")
