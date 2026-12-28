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
import sys
from pathlib import Path

from pydicom import __version__ as pydicom_version, dcmread
from pydicom.uid import JPEGBaseline8Bit, JPEG2000, JPEG2000Lossless, generate_uid
from pydicom.encaps import encapsulate
from pydicom.multival import MultiValue
from pydicom.pixel_data_handlers.util import convert_color_space
from PIL import Image

SUPPORTED_PHOTOMETRICS = {
    1: ("MONOCHROME1", "MONOCHROME2"),
    3: ("RGB", "YBR_FULL", "YBR_FULL_422", "YBR_RCT", "YBR_ICT"),
}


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


def encode_jpeg_frames(ds):
    """Return one 8-bit JPEG per frame. Raise ValueError for layouts JPEG baseline cannot hold."""
    if (ds.BitsAllocated, ds.BitsStored, ds.PixelRepresentation) != (8, 8, 0):
        raise ValueError(f"unsupported bit depth (need unsigned 8-bit): allocated={ds.BitsAllocated}, "
                         f"stored={ds.BitsStored}, signed={ds.PixelRepresentation}")
    photometric = ds.PhotometricInterpretation
    if photometric not in SUPPORTED_PHOTOMETRICS.get(ds.SamplesPerPixel, ()):
        raise ValueError(f"unsupported color layout: {photometric}, {ds.SamplesPerPixel} samples per pixel")

    arr = ds.pixel_array
    # pydicom 3 already returns RGB here; pydicom 2 does not
    if pydicom_version.startswith("2.") and photometric in ("YBR_FULL", "YBR_FULL_422"):
        arr = convert_color_space(arr, photometric, "RGB")

    frames = []
    for frame in arr if int(ds.get("NumberOfFrames") or 1) > 1 else [arr]:
        with io.BytesIO() as buff:
            # 4:2:2 matches the YBR_FULL_422 written for color output
            Image.fromarray(frame).save(buff, format='JPEG', subsampling="4:2:2")
            frames.append(buff.getvalue())
    return frames


def _reencode_file(dicom_path, output_dir):
    filename = os.path.basename(dicom_path)
    ds = dcmread(dicom_path)

    # Only re-encode if it's JPEG 2000
    if ds.file_meta.TransferSyntaxUID not in (JPEG2000, JPEG2000Lossless):
        print(f"Skipping {filename}: Not JPEG2000 Transfer Syntax")
        return

    frames = encode_jpeg_frames(ds)

    # Create a copy or modify original
    new_ds = ds.copy()

    # Update the file meta to JPEG Baseline
    new_ds.file_meta.TransferSyntaxUID = JPEGBaseline8Bit

    # Encapsulate new JPEG data
    new_ds.PixelData = encapsulate(frames)
    raw_size = ds.Rows * ds.Columns * ds.SamplesPerPixel * len(frames)
    mark_as_lossy_derivative(new_ds, raw_size / sum(map(len, frames)))

    if ds.SamplesPerPixel == 3:
        new_ds.PhotometricInterpretation = "YBR_FULL_422"
        new_ds.PlanarConfiguration = 0
    # Offsets into the old JPEG 2000 stream are wrong for the new one
    for keyword in ("ExtendedOffsetTable", "ExtendedOffsetTableLengths"):
        if keyword in new_ds:
            delattr(new_ds, keyword)

    new_ds.is_little_endian = True
    new_ds.is_implicit_VR = False

    # Save to output
    base_name, _ = os.path.splitext(filename)
    out_path = os.path.join(output_dir, base_name + "_jpeg.dcm")
    new_ds.save_as(out_path, write_like_original=False)
    print(f"Re-encoded and saved: {out_path}")


def for_each_dicom(input_dir, output_dir, convert):
    """Run convert(path, output_dir) on every .dcm file. Return the names of files that failed."""
    Path(output_dir).mkdir(exist_ok=True, parents=True)

    failed = []
    for filename in os.listdir(input_dir):
        if not filename.lower().endswith(".dcm"):
            continue
        try:
            convert(os.path.join(input_dir, filename), output_dir)
        except Exception as e:  # one bad file must not stop the batch
            print(f"Failed {filename}: {type(e).__name__}: {e}", file=sys.stderr)
            failed.append(filename)
    return failed


def reencode_jpeg2000_as_jpeg_dicom(input_dir, output_dir="processed"):
    return for_each_dicom(input_dir, output_dir, _reencode_file)


if __name__ == "__main__":
    input_folder = "../img"  # or whatever path
    failures = reencode_jpeg2000_as_jpeg_dicom(input_folder)
    print(f"Done! {len(failures)} failed")
    sys.exit(1 if failures else 0)
