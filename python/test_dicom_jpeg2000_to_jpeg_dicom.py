"""Run from any directory: python -m unittest discover -s python"""
import io
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image
from pydicom import dcmread
from pydicom.encaps import encapsulate, encapsulate_extended
from pydicom.uid import JPEG2000Lossless, JPEGBaseline8Bit

from dicom_jpeg2000_to_jpeg import process_dicom_directory
from dicom_jpeg2000_to_jpeg_dicom import mark_as_lossy_derivative, reencode_jpeg2000_as_jpeg_dicom

IMG_DIR = Path(__file__).resolve().parent.parent / "img"


def write_j2k(path, frames, photometric, **attrs):
    ds = dcmread(IMG_DIR / "test_jpeg2000.dcm")
    encoded = []
    for frame in frames:
        buff = io.BytesIO()
        Image.fromarray(frame).save(buff, "JPEG2000", no_jp2=True, mct=int(photometric == "YBR_RCT"))
        encoded.append(buff.getvalue())
    ds.file_meta.TransferSyntaxUID = JPEG2000Lossless
    ds.PixelData = encapsulate(encoded)
    ds.Rows, ds.Columns = frames[0].shape[:2]
    ds.PhotometricInterpretation = photometric
    if frames[0].ndim == 3:
        ds.SamplesPerPixel = 3
        ds.PlanarConfiguration = 0
    if len(frames) > 1:
        ds.NumberOfFrames = len(frames)
        ds.PixelData, ds.ExtendedOffsetTable, ds.ExtendedOffsetTableLengths = encapsulate_extended(encoded)
    for keyword, value in attrs.items():
        setattr(ds, keyword, value)
    ds.save_as(path)


class ReencodeTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.src = Path(tmp.name) / "in"
        self.out = Path(tmp.name) / "out"
        self.src.mkdir()

    def test_every_frame_is_kept(self):
        write_j2k(self.src / "a.dcm", [np.full((32, 48), v, np.uint8) for v in (10, 120, 240)], "MONOCHROME2")
        self.assertEqual(reencode_jpeg2000_as_jpeg_dicom(self.src, self.out), [])
        ds = dcmread(self.out / "a_jpeg.dcm")
        self.assertEqual(ds.NumberOfFrames, 3)
        self.assertNotIn("ExtendedOffsetTable", ds)
        self.assertNotIn("ExtendedOffsetTableLengths", ds)
        for frame, value in zip(ds.pixel_array, (10, 120, 240), strict=True):
            self.assertLess(abs(frame.astype(int) - value).max(), 3)

        self.assertEqual(process_dicom_directory(self.src, self.out), [])
        self.assertEqual(sorted(p.name for p in self.out.glob("*.jpg")),
                         ["a_frame0001.jpg", "a_frame0002.jpg", "a_frame0003.jpg"])

    def test_color_attributes_match_jpeg(self):
        rgb = np.full((32, 32, 3), (200, 50, 20), np.uint8)
        write_j2k(self.src / "rct.dcm", [rgb], "YBR_RCT")
        write_j2k(self.src / "full.dcm", [np.array(Image.fromarray(rgb).convert("YCbCr"))], "YBR_FULL")
        self.assertEqual(reencode_jpeg2000_as_jpeg_dicom(self.src, self.out), [])
        self.assertEqual(process_dicom_directory(self.src, self.out), [])
        for name in ("rct", "full"):
            ds = dcmread(self.out / f"{name}_jpeg.dcm")
            self.assertEqual(ds.PhotometricInterpretation, "YBR_FULL_422")
            pixel = Image.open(self.out / f"{name}.jpg").getpixel((5, 5))
            self.assertLess(max(abs(a - b) for a, b in zip(pixel, (200, 50, 20))), 5)

    def test_bad_files_are_reported_and_batch_continues(self):
        gray = np.zeros((16, 16), np.uint8)
        (self.src / "a_unreadable.dcm").write_bytes(b"not dicom")
        write_j2k(self.src / "b_16bit.dcm", [gray.astype(np.uint16)], "MONOCHROME2",
                  BitsAllocated=16, BitsStored=16, HighBit=15)
        write_j2k(self.src / "c_palette.dcm", [gray], "PALETTE COLOR")
        write_j2k(self.src / "d_good.dcm", [gray], "MONOCHROME2")
        bad = ["a_unreadable.dcm", "b_16bit.dcm", "c_palette.dcm"]
        self.assertEqual(sorted(reencode_jpeg2000_as_jpeg_dicom(self.src, self.out)), bad)
        self.assertEqual(sorted(process_dicom_directory(self.src, self.out)), bad)
        self.assertEqual(sorted(p.name for p in self.out.iterdir()), ["d_good.jpg", "d_good_jpeg.dcm"])

    def test_output_is_decodable_lossy_derivative(self):
        src = dcmread(IMG_DIR / "test_jpeg2000.dcm")
        with tempfile.TemporaryDirectory() as out:
            reencode_jpeg2000_as_jpeg_dicom(IMG_DIR, out)
            ds = dcmread(Path(out) / "test_jpeg2000_jpeg.dcm")

        self.assertEqual(ds.file_meta.TransferSyntaxUID, JPEGBaseline8Bit)
        self.assertNotEqual(ds.SOPInstanceUID, src.SOPInstanceUID)
        self.assertEqual(ds.file_meta.MediaStorageSOPInstanceUID, ds.SOPInstanceUID)
        self.assertEqual(list(ds.ImageType), ["DERIVED", "SECONDARY"])
        self.assertEqual(ds.LossyImageCompression, "01")
        self.assertEqual(ds.LossyImageCompressionMethod, "ISO_10918_1")
        diff = abs(ds.pixel_array.astype(int) - src.pixel_array.astype(int))
        self.assertLess(diff.mean(), 3)

    def test_history_is_appended(self):
        ds = dcmread(IMG_DIR / "test_jpeg2000.dcm")
        ds.ImageType = ["ORIGINAL", "PRIMARY", "AXIAL"]
        ds.LossyImageCompressionRatio = "10"
        ds.LossyImageCompressionMethod = "ISO_15444_1"
        mark_as_lossy_derivative(ds, 5)
        self.assertEqual(list(ds.ImageType), ["DERIVED", "PRIMARY", "AXIAL"])
        self.assertEqual([float(r) for r in ds.LossyImageCompressionRatio], [10, 5])
        self.assertEqual(list(ds.LossyImageCompressionMethod), ["ISO_15444_1", "ISO_10918_1"])


if __name__ == "__main__":
    unittest.main()
