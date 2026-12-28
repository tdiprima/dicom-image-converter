"""Run from any directory: python -m unittest discover -s python"""
import tempfile
import unittest
from pathlib import Path

from pydicom import dcmread
from pydicom.uid import JPEGBaseline8Bit

from dicom_jpeg2000_to_jpeg_dicom import mark_as_lossy_derivative, reencode_jpeg2000_as_jpeg_dicom

IMG_DIR = Path(__file__).resolve().parent.parent / "img"


class ReencodeTest(unittest.TestCase):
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
