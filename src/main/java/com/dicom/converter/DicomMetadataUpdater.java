package com.dicom.converter;

import org.dcm4che3.data.Attributes;
import org.dcm4che3.data.Fragments;
import org.dcm4che3.data.Tag;
import org.dcm4che3.io.DicomInputStream;
import org.dcm4che3.io.DicomOutputStream;
import org.dcm4che3.data.UID;
import org.dcm4che3.data.VR;
import org.dcm4che3.data.Value;
import org.dcm4che3.util.UIDUtils;

import java.io.File;
import java.io.IOException;
import java.util.Arrays;
import java.util.Locale;

/**
 * Updates DICOM Encoding
 *
 * @author tdiprima
 */
public class DicomMetadataUpdater {

    public static void updateDicomWithJPEG(File dicomFile, byte[] jpegData, File outputDicomFile) throws IOException {
        Attributes dicomAttributes;

        // Read the existing DICOM file
        try (DicomInputStream dis = new DicomInputStream(dicomFile)) {
            dicomAttributes = dis.readDataset(-1, -1);
        }

        markAsLossyDerivative(dicomAttributes, jpegData.length);

        // Offsets into the old JPEG 2000 stream are wrong for the new one
        dicomAttributes.remove(Tag.ExtendedOffsetTable);
        dicomAttributes.remove(Tag.ExtendedOffsetTableLengths);

        // Replace PixelData with encapsulated JPEG; dcm4che pads odd-length fragments
        Fragments fragments = dicomAttributes.newFragments(Tag.PixelData, VR.OB, 2);
        fragments.add(Value.NULL); // Empty Basic Offset Table
        fragments.add(jpegData);

        // Write the updated DICOM file to the specified output path
        try (DicomOutputStream dos = new DicomOutputStream(outputDicomFile)) {
            dos.writeDataset(dicomAttributes.createFileMetaInformation(UID.JPEGBaseline8Bit), dicomAttributes);
        }
    }

    // DICOM PS3.3 C.7.6.1.1.5: a lossy copy is a new, derived instance that keeps earlier compression history
    private static void markAsLossyDerivative(Attributes attrs, int compressedLength) {
        attrs.setString(Tag.SOPInstanceUID, VR.UI, UIDUtils.createUID());

        String[] imageType = attrs.getStrings(Tag.ImageType);
        if (imageType == null || imageType.length < 2) {
            imageType = new String[]{"DERIVED", "SECONDARY"};
        }
        imageType[0] = "DERIVED";
        attrs.setString(Tag.ImageType, VR.CS, imageType);

        double rawLength = (double) attrs.getInt(Tag.Rows, 0) * attrs.getInt(Tag.Columns, 0)
                * attrs.getInt(Tag.SamplesPerPixel, 1) * attrs.getInt(Tag.BitsAllocated, 8) / 8;
        attrs.setString(Tag.LossyImageCompression, VR.CS, "01");
        append(attrs, Tag.LossyImageCompressionRatio, VR.DS,
                String.format(Locale.ROOT, "%.2f", rawLength / compressedLength));
        append(attrs, Tag.LossyImageCompressionMethod, VR.CS, "ISO_10918_1");
    }

    private static void append(Attributes attrs, int tag, VR vr, String value) {
        String[] old = attrs.getStrings(tag);
        String[] values = old == null ? new String[1] : Arrays.copyOf(old, old.length + 1);
        values[values.length - 1] = value;
        attrs.setString(tag, vr, values);
    }

}
