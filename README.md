# DICOM Image Converter
![License](https://img.shields.io/github/license/tdiprima/dicom-image-converter)
![Languages](https://img.shields.io/github/languages/top/tdiprima/dicom-image-converter)
![Contributions](https://img.shields.io/badge/contributions-welcome-brightgreen)

This project aims to:

- Read DICOM files from a directory.
- Detect the image encoding (JPEG, JPEG 2000, etc.).
- Convert JPEG 2000 images to standard JPEG.
- Update the DICOM metadata to reflect the conversion.
- Save the processed DICOM files without modifying the originals.

---

## Current Status

### Java Maven Code
- **What Works**:
  - Reads DICOM files.
  - Detects some image encodings correctly.
  - Re-encodes single-frame, unsigned 8-bit grayscale JPEG 2000 → JPEG.
- **Known Limitations**:
  - Multi-frame, color and high-bit-depth images are rejected with an error. No output is written for them.
  - If any file fails, the program continues with the rest, then exits with status 1.

### Getting Started

```sh
mvn clean package
java -jar target/dicom-image-converter-1.0-SNAPSHOT.jar ./img/
```

### Python Scripts

- **Scripts**:
  - `dicom_jpeg2000_to_jpeg.py` – Decodes JPEG/JPEG 2000 DICOM images to `.jpg` files.
  - `dicom_jpeg2000_to_jpeg_dicom.py` – Re-encodes JPEG 2000 DICOMs into standard JPEG DICOMs.
- **Supported input**: unsigned 8-bit grayscale or color, single-frame or multi-frame. `dicom_jpeg2000_to_jpeg.py` writes one numbered `.jpg` per frame for multi-frame files.
- **Errors**: other layouts (such as 12-bit or 16-bit images) and unreadable files are reported and skipped. The script then exits with status 1.
- **Dependencies**:
  - [pydicom](https://pydicom.github.io/) (tested with 2.4.4, 3.0.1 and 3.0.2; 4.x is not supported)
  - [pylibjpeg](https://github.com/pydicom/pylibjpeg)
  - [pylibjpeg-openjpeg](https://github.com/pydicom/pylibjpeg-openjpeg)
  - [Pillow](https://pillow.readthedocs.io/en/stable/)

The Python solution is currently the most reliable way to re-encode JPEG 2000 DICOMs to JPEG.

---

## Future Plans

1. **Java Codec Improvements**  
   Support multi-frame and color images in Java.

2. **Refinement & Testing**  
   Support 16-bit grayscale images.

3. **Documentation**  
   Provide step-by-step usage instructions for both the Java code and the Python scripts.

---

## Getting Started (Python)

1. **Install Dependencies**:

   ```bash
   pip install "pydicom>=2.4.4,<3.1" pillow pylibjpeg pylibjpeg-openjpeg
   ```

2. **Run the Conversion**:

   ```bash
   python dicom_jpeg2000_to_jpeg_dicom.py
   ```

   This will read `.dcm` files from `../img` by default and save re-encoded DICOM files in a new `processed/` folder.

---

## License
[MIT](LICENSE)
