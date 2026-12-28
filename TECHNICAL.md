# Technical reference

For the quick start, see the [README](README.md).

## Which tool to use

| Tool | Output | Use it for |
|---|---|---|
| `python/dicom_jpeg2000_to_jpeg_dicom.py` | JPEG DICOM | **Recommended.** Handles grayscale, color, and multi-frame images. |
| `python/dicom_jpeg2000_to_jpeg.py` | `.jpg` files | Viewing images outside DICOM software. |
| Java command-line program | JPEG DICOM | Single-frame grayscale images only. |

## Supported input

| | Python | Java |
|---|---|---|
| Bit depth | Unsigned 8-bit | Unsigned 8-bit |
| Grayscale (`MONOCHROME1`, `MONOCHROME2`) | Yes | Yes |
| Color (`RGB`, `YBR_FULL`, `YBR_FULL_422`, `YBR_RCT`, `YBR_ICT`) | Yes | No |
| Multi-frame | Yes | No |
| Palette color | No | No |

Both DICOM converters accept these transfer syntaxes and skip all others:

- `1.2.840.10008.1.2.4.90`: JPEG 2000, lossless only
- `1.2.840.10008.1.2.4.91`: JPEG 2000, lossy or lossless

Output is always JPEG Baseline, `1.2.840.10008.1.2.4.50`. See the [transfer syntax notes](docs/transfer_syntax.md) for the pydicom names.

## Python

### Dependencies

- [pydicom](https://pydicom.github.io/) 2.4.4 through 3.0.x (tested with 2.4.4, 3.0.1, and 3.0.2; 4.x is not supported)
- [Pillow](https://pillow.readthedocs.io/en/stable/)
- [pylibjpeg](https://github.com/pydicom/pylibjpeg)
- [pylibjpeg-openjpeg](https://github.com/pydicom/pylibjpeg-openjpeg)

### Folders

The scripts take no command-line arguments. Run directly, they read `../img` and write to `processed/`, both relative to the current directory. **Run them from `python/`.**

For other folders, call the function, as the README shows.

### Export `.jpg` files

From `python/`, using the sample image:

```bash
python dicom_jpeg2000_to_jpeg.py
```

Using your own folders:

```bash
python -c 'import sys; from dicom_jpeg2000_to_jpeg import process_dicom_directory as convert; sys.exit(bool(convert(sys.argv[1], sys.argv[2])))' "/path/to/input" "/path/to/output"
```

- Output is `<name>.jpg`, or `<name>_frame0001.jpg`, `<name>_frame0002.jpg`, and so on for multi-frame files.
- JPEG 2000 input is supported, as is DICOM that already uses JPEG Baseline or Extended (`.50`, `.51`), within the 8-bit limit.
- JPEG Lossless `.57` is attempted, but the listed dependencies include no decoder for it. JPEG Lossless `.70` is skipped.
- DICOM metadata is not copied to the `.jpg`. Any patient text visible in the image remains.
- `MONOCHROME1` pixels are not inverted, so those images can look like negatives.

### Helper scripts

These are for creating and checking the sample. Normal use does not need them. Run them from `python/`.

| Script | Purpose |
|---|---|
| `verify_dicom.py` | Prints the transfer syntax of `../img/test_jpeg2000.dcm`. |
| `create_dicom.py` | Wraps `output_image.jp2` in a DICOM file, `python/test_jpeg2000.dcm`. It does not update the copy in `img/`. |
| `convert_jpg.sh` | Converts `input_image.jpg` to PNG, then to JPEG 2000. Overwrites `input_image.png` and `output_image.jp2`. Needs ImageMagick (`convert`) and OpenJPEG (`opj_compress`). You must supply `input_image.jpg`. |

## Java

**Requires:** Maven and a JDK. **Use JDK 17 or newer** (checked with 21). The project's own code targets Java 8, but the bundled OpenCV classes are compiled for Java 17. Older versions are untested.

From the project root:

```bash
mvn clean package
java -jar target/dicom-image-converter-1.0-SNAPSHOT.jar ./img/
```

- The one required argument is the input folder.
- Output goes to a `processed/` folder **inside the input folder**, so that folder must be writable.
- Output files keep their original names. Existing files in `processed/` are overwritten.
- The `SLF4J(W): No SLF4J providers were found` warning is harmless.

## Exit codes

| Code | Meaning |
|---|---|
| `0` | No file failed. Files may have been skipped, or none found. |
| `1` | At least one file failed. For Java, also a missing or invalid folder argument. |

A failed file does not stop the batch. Errors go to standard error.

## What changes in the output DICOM

A lossy copy is a new image under DICOM PS3.3 C.7.6.1.1.5, so both converters:

- Assign a new SOP Instance UID
- Set the first `ImageType` value to `DERIVED`
- Set `LossyImageCompression` to `01`
- Append to the compression ratio and method history
- Remove extended offset tables, which no longer match the image data

Python color output is marked `YBR_FULL_422`. Other metadata, **including patient details**, is kept.

## Code layout

| File | Role |
|---|---|
| `python/dicom_jpeg2000_to_jpeg_dicom.py` | DICOM conversion, plus the encoding and batch code shared by both Python converters |
| `python/dicom_jpeg2000_to_jpeg.py` | `.jpg` export |
| `Main.java` | Java command line and batch loop |
| `DicomProcessor.java` | Reads files and detects the transfer syntax |
| `ImageConverter.java` | Checks the layout, decodes JPEG 2000, and encodes JPEG |
| `DicomMetadataUpdater.java` | Writes the new DICOM file |

Java sources are in `src/main/java/com/dicom/converter/`. Java decodes with the pure-Java `jai-imageio-jpeg2000` reader, so no native OpenCV library is needed.

## Tests

From the project root, with the Python environment active:

```bash
python -m unittest discover -s python
mvn test
```

## Planned

- Multi-frame and color support in Java
- 16-bit grayscale support
