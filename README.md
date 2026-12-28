# DICOM Image Converter

![License](https://img.shields.io/github/license/tdiprima/dicom-image-converter)
![Languages](https://img.shields.io/github/languages/top/tdiprima/dicom-image-converter)
![Contributions](https://img.shields.io/badge/contributions-welcome-brightgreen)

Converts medical images (DICOM files) from JPEG 2000 to standard JPEG, for software that cannot open JPEG 2000. Your original files are not changed.

## Quick start

**You need:** Python 3.10 or newer. The commands below are for macOS or Linux.

From the project folder, install once:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install "pydicom>=2.4.4,<3.1" pillow pylibjpeg pylibjpeg-openjpeg
```

Then try the included sample image:

```bash
cd python
python dicom_jpeg2000_to_jpeg_dicom.py
```

Success looks like this:

```text
Re-encoded and saved: processed/test_jpeg2000_jpeg.dcm
Done! 0 failed
```

## Convert your own files

Still in the `python` folder, **replace the two paths at the end** (input folder, then output folder):

```bash
python -c 'import sys; from dicom_jpeg2000_to_jpeg_dicom import reencode_jpeg2000_as_jpeg_dicom as convert; sys.exit(bool(convert(sys.argv[1], sys.argv[2])))' "/path/to/input" "/path/to/output"
```

Use a new, empty output folder. Existing files with the same name are overwritten.

## Find your results

The sample goes to `python/processed/`. Your own files go to the output folder you chose.

| Message | Meaning |
|---|---|
| `Re-encoded and saved` | Converted. The new file name ends in `_jpeg.dcm`. |
| `Skipping` | Not JPEG 2000. **No output file is written.** |
| `Failed` | Unreadable or unsupported. The other files still run. |

**Compare the number of input and output files.** Skipped files do not count as failures.

## Watch out for

- **Patient data stays in the output.** This tool does not anonymize. Keep real patient files out of this repository.
- **Quality loss is permanent.** Standard JPEG discards some image detail. Keep the originals.
- **Only 8-bit images work.** 12-bit and 16-bit images are rejected.
- **Subfolders are ignored**, and file names must end in `.dcm`.

## More

- [TECHNICAL.md](TECHNICAL.md): plain `.jpg` export, the Java version, supported formats, exit codes, and tests
- [MIT License](LICENSE)
