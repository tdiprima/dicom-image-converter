"""
Re-encodes a JPEG2000 DICOM as a new DICOM with standard JPEG (baseline) compression.
Author: tdiprima
Version: 1.0
License: MIT
"""

__author__ = 'tdiprima'
__version__ = '1.0'
__license__ = 'MIT'

import io
import os
from pathlib import Path

from pydicom import dcmread
from pydicom.uid import JPEGBaseline8Bit, JPEG2000, JPEG2000Lossless, generate_uid
from pydicom.encaps import encapsulate
from pydicom.multival import MultiValue
from PIL import Image


def _append(ds, keyword, value):
    old = ds.get(keyword)
    if old is None or old == "":
        old = []
    elif not isinstance(old, MultiValue):
        old = [old]
    setattr(ds, keyword, [*old, value])


def mark_as_lossy_derivative(ds, ratio):
    """Give a lossy copy its own identity and compression history (DICOM PS3.3 C.7.6.1.1.5)."""
    ds.SOPInstanceUID = generate_uid()
    ds.file_meta.MediaStorageSOPInstanceUID = ds.SOPInstanceUID

    image_type = ds.get("ImageType")
    if not isinstance(image_type, MultiValue) or len(image_type) < 2:
        image_type = ["DERIVED", "SECONDARY"]
    ds.ImageType = ["DERIVED", *image_type[1:]]

    ds.LossyImageCompression = "01"
    _append(ds, "LossyImageCompressionRatio", f"{ratio:.2f}")
    _append(ds, "LossyImageCompressionMethod", "ISO_10918_1")


def reencode_jpeg2000_as_jpeg_dicom(input_dir, output_dir="processed"):
    Path(output_dir).mkdir(exist_ok=True, parents=True)

    for filename in os.listdir(input_dir):
        if not filename.lower().endswith(".dcm"):
            continue

        dicom_path = os.path.join(input_dir, filename)
        ds = dcmread(dicom_path)

        tsuid = ds.file_meta.TransferSyntaxUID
        is_jpeg2000 = tsuid in (JPEG2000, JPEG2000Lossless,
                                "1.2.840.10008.1.2.4.90",
                                "1.2.840.10008.1.2.4.91")
        tsuid.startswith("1.2.840.10008.1.2.4.5")

        # Only re-encode if it's JPEG 2000
        if not is_jpeg2000:
            print(f"Skipping {filename}: Not JPEG2000 Transfer Syntax")
            continue

        # Decode
        arr = ds.pixel_array

        # Re-compress to baseline JPEG in memory
        with io.BytesIO() as buff:
            Image.fromarray(arr).save(buff, format='JPEG')
            jpeg_bytes = buff.getvalue()

        # Create a copy or modify original
        new_ds = ds.copy()

        # Update the file meta to JPEG Baseline
        new_ds.file_meta.TransferSyntaxUID = JPEGBaseline8Bit

        # Encapsulate new JPEG data
        new_ds.PixelData = encapsulate([jpeg_bytes])
        mark_as_lossy_derivative(new_ds, arr.nbytes / len(jpeg_bytes))

        new_ds.is_little_endian = True
        new_ds.is_implicit_VR = False

        # Save to output
        base_name, _ = os.path.splitext(filename)
        out_path = os.path.join(output_dir, base_name + "_jpeg.dcm")
        new_ds.save_as(out_path, write_like_original=False)
        print(f"Re-encoded and saved: {out_path}")


if __name__ == "__main__":
    input_folder = "../img"  # or whatever path
    reencode_jpeg2000_as_jpeg_dicom(input_folder)
    print("Done!")
