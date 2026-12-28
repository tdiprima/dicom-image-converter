# 🩻 DICOM Image Converter

Got DICOM images that your software refuses to open? This tool converts them from JPEG 2000 to standard JPEG.

Your original files stay untouched. No drama.

## 🚀 Quick Start

**What you need:** Python 3.10 or newer. These commands work on macOS and Linux.

From the project folder, run this one-time setup:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install "pydicom>=2.4.4,<3.1" pillow pylibjpeg pylibjpeg-openjpeg
```

Give it a test drive with the included sample image:

```bash
cd python
python dicom_jpeg2000_to_jpeg_dicom.py
```

If everything went well, you'll see:

```text
Re-encoded and saved: processed/test_jpeg2000_jpeg.dcm
Done! 0 failed
```

You're good to go. 🎉

## 🔄 Convert Your Own Files

Still in the `python` folder? Cool.

Run the following command, **replacing the last two paths** with your input and output folders:

```bash
python -c 'import sys; from dicom_jpeg2000_to_jpeg_dicom import reencode_jpeg2000_as_jpeg_dicom as convert; sys.exit(bool(convert(sys.argv[1], sys.argv[2])))' "/path/to/input" "/path/to/output"
```

Use a fresh, empty output folder. Files with matching names will get overwritten. You've been warned.

## 📂 Where's My Stuff?

- **Sample image:** `python/processed/`
- **Your images:** Whatever output folder you specified.

Here's what those terminal messages actually mean:

| Message | Translation |
|---|---|
| `Re-encoded and saved` | Success! Your new file ends in `_jpeg.dcm`. |
| `Skipping` | Not JPEG 2000. No output file is created. |
| `Failed` | Something's unreadable or unsupported. The remaining files keep processing. |

**Do a quick sanity check:** Compare your input and output file counts. Skipped files don't count as failures.

## ⚠️ Things You Really Shouldn't Ignore

- 🔒 **Patient data stays intact.** This tool does NOT anonymize anything. Keep real patient files out of this repo.
- 📉 **Quality loss is permanent.** Standard JPEG sacrifices some image detail. Keep your originals.
- 🚫 **8-bit images only.** 12-bit and 16-bit images are a no-go.
- 📁 **No subfolder scanning.** Files must be directly inside the input folder and end in `.dcm`.

## 🧠 Wanna Nerd Out?

- [TECHNICAL.md](TECHNICAL.md) — Plain `.jpg` export, Java version, supported formats, exit codes, and tests.
- [MIT License](LICENSE) — The legal stuff.

<br>
