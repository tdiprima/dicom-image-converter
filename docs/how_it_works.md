# How This System Works

## 1. What It Does

A DICOM file is a medical image file. It holds two things: **a picture** and **a set of labels** describing it (patient, study, image size, and so on).

The picture is usually compressed. Some files use **JPEG 2000**, which not all software can open. This system swaps that picture for a **standard JPEG** version, which far more software understands.

**Folder of JPEG 2000 DICOM files → unpack each picture, recompress it, correct the labels → folder of standard JPEG DICOM files**

The originals are never modified.

There are three converters in the repo:

| Converter | Final output | Handles |
|---|---|---|
| Python DICOM converter (the main one) | New `.dcm` files | Grayscale, color, multiple frames |
| Python image exporter | Plain `.jpg` files | Grayscale, color, multiple frames |
| Java converter | New `.dcm` files | One grayscale frame per file |

The two Python converters share most of their code. The Java one is a separate program that does the same jobs with stricter limits. This document follows the Python DICOM converter and points out where the others differ.

## 2. The Whole Process in 60 Seconds

1. Look in the input folder for files ending in `.dcm`.
2. Open one and check how its picture is compressed.
3. Not JPEG 2000? Skip it.
4. Check that standard JPEG can hold this kind of picture. If not, report a failure.
5. Unpack the picture into raw pixels.
6. Compress those pixels as standard JPEG.
7. Put the new JPEG into a copy of the DICOM data, and correct the labels that are no longer true.
8. Save the copy under a new name.
9. Repeat for every file, then report whether any failed.

```text
            Input folder
                 |
                 v
        Find the .dcm files
                 |
                 v
   +--> Open the next file
   |             |
   |             v
   |    Is it JPEG 2000? ------- no ----> Skip it -----------+
   |             | yes                                       |
   |             v                                           |
   |    Can JPEG hold it? ------ no ----> Record a failure --+
   |             | yes                                       |
   |             v                                           |
   |    Unpack to raw pixels                                 |
   |             |                                           |
   |             v                                           |
   |    Compress as standard JPEG                            |
   |             |                                           |
   |             v                                           |
   |    Swap picture, correct labels                         |
   |             |                                           |
   |             v                                           |
   |    Save the new file                                    |
   |             |                                           |
   +--- more? ---+<------------------------------------------+
                 |
                 v no more files
        Report: 0 = no failures, 1 = something failed
```

An error at any step, such as an unreadable file, also counts as a failure for that file.

## 3. The Major Jobs

### Job 1: Find the Files and Keep the Batch Moving

**What and why:** The system converts a whole folder at a time. One broken file must not ruin the run.

**Starts with:** An input folder and an output folder.

**How it works:**

- It creates the output folder if needed.
- It picks up files directly inside the input folder whose names end in `.dcm`, in upper or lower case. It does not search subfolders.
- It sends each file through Jobs 2 to 6 separately. If one fails, it prints the reason, remembers the failure, and moves on.

**Produces:** One file path at a time, which goes to Job 2.

### Job 2: Decide Whether the File Needs Converting

**What and why:** Only JPEG 2000 files have the problem this system solves.

**Starts with:** One opened DICOM file.

**How it works:** Every DICOM file carries a **transfer syntax**: a code that says how its data is stored. The system reads that code and does not guess from the picture itself.

| Code | Meaning | Decision |
|---|---|---|
| `1.2.840.10008.1.2.4.90` | JPEG 2000, lossless only | Convert |
| `1.2.840.10008.1.2.4.91` | JPEG 2000, lossy or lossless | Convert |
| Anything else | Some other format | Skip |

A skipped file produces **no output**. It is not copied across, and it does not count as a failure.

**Where the others differ:** The `.jpg` exporter also accepts DICOM files whose code starts with `1.2.840.10008.1.2.4.5`, a group of older JPEG formats. Its goal is to get a viewable picture out, whichever JPEG type is inside.

**Produces:** A yes or no. Files that get a yes go to Job 3.

### Job 3: Check That JPEG Can Hold the Picture

**What and why:** The output format, JPEG Baseline, stores only 8 bits per value: 256 levels of brightness. Many medical images use 12 or 16 bits. Squeezing those into 8 would mean throwing away detail or choosing how to rescale it. The system refuses instead of quietly damaging the image.

**Starts with:** The labels that describe the pixels.

**How it works:** All of these must be true:

- Values are 8-bit and unsigned (no negative numbers).
- The picture has either one value per pixel (grayscale) or three (color).
- The color layout is one the system knows. Palette color, where pixels are numbers pointing into a color table, is rejected.

**Where Java differs:** It accepts only one grayscale frame. Color and multi-frame files fail.

**Produces:** Approval to continue to Job 4, or a failure with a specific reason.

### Job 4: Unpack the Picture and Compress It Again

**What and why:** JPEG 2000 and standard JPEG work in completely different ways, despite the names. Relabeling the file would not work. The picture has to be fully unpacked, then compressed again.

**Starts with:** The JPEG 2000 data and the labels approved in Job 3.

**How it works:**

1. **Unpack.** A decoder turns the JPEG 2000 data into a plain grid of pixel values.
2. **Sort out color.** Some color images store brightness and color separately (known as YBR) rather than as red, green, and blue. Color pixels are brought to RGB first, so the JPEG encoder receives what it expects.
3. **Split into frames.** One DICOM file can hold several pictures, like a short video. Each frame is handled separately.
4. **Compress.** Each frame becomes its own standard JPEG. The code sets no quality level, so the image library's default applies.

**This step loses detail permanently.** Standard JPEG makes files small by discarding some fine detail. That is true even when the original was lossless.

**Where Java differs:** After unpacking, it also checks that the picture's real width and height match the labels, and fails the file if they do not.

**Produces:** One standard JPEG per frame. These go to Job 5, except in the `.jpg` exporter, which jumps to Job 6.

### Job 5: Swap the Picture and Correct the Labels

**What and why:** The new picture cannot just be dropped in. Several labels still describe the old one, and wrong labels could make software misread the file or mistake it for the original.

**Starts with:** The new JPEG frames and a copy of the original DICOM data.

**How it works:** The JPEG frames are wrapped in the container structure DICOM requires for compressed pictures. Then the labels are updated:

| Label | Change | Reason |
|---|---|---|
| Transfer syntax | Now says JPEG Baseline | Tells software how to read the picture |
| Image ID (SOP Instance UID) | A new unique ID | The picture changed, so this is a different image |
| Image type | First value becomes `DERIVED` | Says it was made from another image |
| Lossy compression flag | Set to `01` | Warns that detail was lost |
| Compression ratio and method | New entry **added to** any existing ones | Keeps the full compression history |
| Color layout (color only) | Set to `YBR_FULL_422` | Matches how the new JPEG stores color |
| Extended offset tables | Removed | They pointed to positions in the old picture data |

The compression ratio is the raw pixel size divided by the total size of the new JPEG data.

Everything else is kept, **including the patient's name and ID**. This system does not anonymize anything.

**Produces:** A complete DICOM dataset with a matching picture and labels, ready for Job 6.

### Job 6: Save the Result and Report

**What and why:** The result goes to a separate file so the original survives.

**Starts with:** The finished dataset from Job 5, or the JPEG frames from Job 4 for the exporter.

**How it works:** Naming depends on the converter. For an input called `scan.dcm`:

| Converter | Output |
|---|---|
| Python DICOM | `scan_jpeg.dcm` in the output folder |
| Python exporter | `scan.jpg`, or `scan_frame0001.jpg`, `scan_frame0002.jpg`, and so on |
| Java | `scan.dcm` in a `processed` folder inside the input folder |

An existing output file with the same name is overwritten.

The `.jpg` exporter skips Job 5, so its files carry no DICOM labels. Any text that is part of the picture itself is still there.

**Produces:** The saved files and, after the last one, an exit code. `0` means nothing failed. `1` means at least one file failed. Skipped files do not affect it. Java also returns `1` if the folder argument is missing or invalid.

## 4. How the Pieces Work Together

Each job hands the next one exactly what it needs:

```text
Job 1  Find files        -- file path ------------->  Job 2
Job 2  Check format      -- "yes, JPEG 2000" ------>  Job 3
Job 3  Check pixels      -- "yes, JPEG can fit" --->  Job 4
Job 4  Recompress        -- new JPEG frames ------->  Job 5
Job 5  Rebuild DICOM     -- finished dataset ------>  Job 6
Job 6  Save and report   -- success or failure ---->  back to Job 1
```

Three connections matter most:

- **The checks come before the real work.** Jobs 2 and 3 stop unsuitable files before anything is unpacked or written.
- **The labels depend on the new picture.** Job 5 needs the actual JPEG size from Job 4 to calculate the compression ratio.
- **The two outputs share a middle.** Both Python converters use the same batch loop, pixel checks, and recompression. They differ in which formats they accept and in what they save.

## 5. Important External Pieces

Everything runs locally. The converters use no database, web service, or AI model.

| Piece | Role |
|---|---|
| **pydicom** (Python) | Opens, edits, and saves DICOM files |
| **pylibjpeg + pylibjpeg-openjpeg** (Python) | Unpack JPEG 2000. pydicom calls them behind the scenes |
| **Pillow** (Python) | Creates the standard JPEG |
| **dcm4che** (Java) | Opens, edits, and saves DICOM files |
| **jai-imageio-jpeg2000** (Java) | Unpacks JPEG 2000 |
| **Java ImageIO** | Creates the standard JPEG |

The DICOM standard is the other outside influence. It is the reason a lossy copy needs a new ID, a `DERIVED` mark, and a compression history.

## 6. End-to-End Example

This follows the sample file, `img/test_jpeg2000.dcm`, through the Python DICOM converter. The numbers come from a real run. JPEG sizes may vary slightly with other library versions.

**The input:** a 256 × 256 grayscale test image, 3,078 bytes, for a made-up patient named `Test^Patient`.

1. **Find it.** The name ends in `.dcm`, so it is picked up.
2. **Check the format.** Its code is `1.2.840.10008.1.2.4.91`, which is JPEG 2000. Convert it.
3. **Check the pixels.** 8-bit, unsigned, one value per pixel, `MONOCHROME2` (ordinary grayscale). JPEG can hold it.
4. **Recompress.** The picture unpacks to 256 × 256 = 65,536 bytes of raw pixels. Those compress to a 1,867-byte JPEG.
5. **Rebuild.** The JPEG goes into a copy of the DICOM data, and the labels change:

   | Label | Before | After |
   |---|---|---|
   | Transfer syntax | JPEG 2000 | JPEG Baseline |
   | Image ID | Original ID | New ID |
   | Image type | Not set | `DERIVED`, `SECONDARY` |
   | Lossy compression flag | Not set | `01` |
   | Compression ratio | Not set | `35.10` (65,536 ÷ 1,867) |
   | Compression method | Not set | `ISO_10918_1` (standard JPEG) |
   | Patient name | `Test^Patient` | `Test^Patient` |

6. **Save and report.** The result is `processed/test_jpeg2000_jpeg.dcm`, 2,704 bytes. The program prints `Done! 0 failed` and exits with `0`.

If this file had been 16-bit, it would have stopped at step 3 with an "unsupported bit depth" message and no output file. The rest of the folder would still have been processed.

## 7. The Simplest Mental Model

Think of a repackaging line. Each box holds a picture and has a label on the outside.

The machine takes a box and reads the label to see whether the picture is packed the JPEG 2000 way. If not, it sets the box aside. If so, it checks that the picture will fit in standard JPEG packaging. Then it unpacks the picture, repacks it as standard JPEG, and puts it in a **new** box. The new label says "this is a copy, here is how it was packed, and some detail was lost." The original box goes back on the shelf untouched.

In one sentence: **it takes JPEG 2000 DICOM files, unpacks each picture, recompresses it as standard JPEG, corrects the labels to match, and saves the result as a new file.**
