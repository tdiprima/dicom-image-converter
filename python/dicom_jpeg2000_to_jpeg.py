"""
Decodes all DICOMs (in the given folder) that use JPEG 2000 or JPEG, and saves them as .jpg files in a processed/ directory.
Author: tdiprima
"""
import os
import sys
from pathlib import Path

from pydicom.filereader import dcmread
from pydicom.uid import JPEG2000, JPEG2000Lossless

from dicom_jpeg2000_to_jpeg_dicom import encode_jpeg_frames, for_each_dicom


def _save_as_jpg(dicom_path, output_dir):
    filename = os.path.basename(dicom_path)
    ds = dcmread(dicom_path)

    # Grab the Transfer Syntax UID
    tsuid = ds.file_meta.TransferSyntaxUID

    # Check if it's JPEG 2000 or JPEG
    is_jpeg2000 = tsuid in (JPEG2000, JPEG2000Lossless)
    # Common JPEG transfer syntaxes (Baseline, Extended, Lossless, etc.)
    is_jpeg = tsuid.startswith("1.2.840.10008.1.2.4.5")

    if not (is_jpeg2000 or is_jpeg):
        print(f"Skipping {filename} (not JPEG or JPEG2000)")
        return

    frames = encode_jpeg_frames(ds)

    # Build output path: same base name, .jpg extension; multi-frame files get one numbered .jpg per frame
    base_name, _ = os.path.splitext(filename)
    for number, jpeg_bytes in enumerate(frames, start=1):
        suffix = f"_frame{number:04d}" if len(frames) > 1 else ""
        out_path = os.path.join(output_dir, base_name + suffix + ".jpg")
        Path(out_path).write_bytes(jpeg_bytes)
        print(f"Saved: {out_path}")


def process_dicom_directory(input_dir, output_dir="processed"):
    return for_each_dicom(input_dir, output_dir, _save_as_jpg)


if __name__ == "__main__":
    input_folder = "../img"
    failures = process_dicom_directory(input_folder, "processed")
    print(f"Done! {len(failures)} failed")
    sys.exit(1 if failures else 0)
