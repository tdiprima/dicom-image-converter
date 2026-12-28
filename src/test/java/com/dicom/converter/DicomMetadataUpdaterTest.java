package com.dicom.converter;

import org.dcm4che3.data.Attributes;
import org.dcm4che3.data.Fragments;
import org.dcm4che3.data.Tag;
import org.dcm4che3.data.UID;
import org.dcm4che3.data.VR;
import org.dcm4che3.io.DicomInputStream;
import org.dcm4che3.io.DicomOutputStream;
import org.junit.Rule;
import org.junit.Test;
import org.junit.rules.TemporaryFolder;

import java.awt.image.BufferedImage;
import java.io.File;
import java.io.IOException;
import java.util.Arrays;

import static org.junit.Assert.assertArrayEquals;
import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertNotEquals;

public class DicomMetadataUpdaterTest {

    @Rule
    public TemporaryFolder tmp = new TemporaryFolder();

    @Test
    public void writesEncapsulatedLossyDerivative() throws IOException {
        Attributes source = new Attributes();
        source.setString(Tag.SOPClassUID, VR.UI, UID.SecondaryCaptureImageStorage);
        source.setString(Tag.SOPInstanceUID, VR.UI, "1.2.3");
        source.setString(Tag.ImageType, VR.CS, "ORIGINAL", "PRIMARY", "AXIAL");
        source.setString(Tag.LossyImageCompression, VR.CS, "01");
        source.setString(Tag.LossyImageCompressionRatio, VR.DS, "10");
        source.setString(Tag.LossyImageCompressionMethod, VR.CS, "ISO_15444_1");
        source.setInt(Tag.Rows, VR.US, 16);
        source.setInt(Tag.Columns, VR.US, 16);
        source.setInt(Tag.BitsAllocated, VR.US, 8);
        source.setInt(Tag.SamplesPerPixel, VR.US, 1);
        File in = tmp.newFile("in.dcm");
        try (DicomOutputStream dos = new DicomOutputStream(in)) {
            dos.writeDataset(source.createFileMetaInformation(UID.JPEG2000), source);
        }

        byte[] jpeg = ImageConverter.encodeAsJPEG(new BufferedImage(16, 16, BufferedImage.TYPE_BYTE_GRAY));
        // Force an odd length so padding is exercised
        byte[] odd = Arrays.copyOf(jpeg, jpeg.length | 1);
        File out = tmp.newFile("out.dcm");
        DicomMetadataUpdater.updateDicomWithJPEG(in, odd, out);

        try (DicomInputStream dis = new DicomInputStream(out)) {
            Attributes meta = dis.readFileMetaInformation();
            Attributes ds = dis.readDataset(-1, -1);
            assertEquals(UID.JPEGBaseline8Bit, meta.getString(Tag.TransferSyntaxUID));
            assertFalse(ds.contains(Tag.TransferSyntaxUID));
            assertNotEquals("1.2.3", ds.getString(Tag.SOPInstanceUID));
            assertEquals(ds.getString(Tag.SOPInstanceUID), meta.getString(Tag.MediaStorageSOPInstanceUID));
            assertArrayEquals(new String[]{"DERIVED", "PRIMARY", "AXIAL"}, ds.getStrings(Tag.ImageType));
            assertEquals("01", ds.getString(Tag.LossyImageCompression));
            assertEquals(2, ds.getStrings(Tag.LossyImageCompressionRatio).length);
            assertArrayEquals(new String[]{"ISO_15444_1", "ISO_10918_1"},
                    ds.getStrings(Tag.LossyImageCompressionMethod));

            Fragments fragments = (Fragments) ds.getValue(Tag.PixelData);
            assertEquals(2, fragments.size());
            assertArrayEquals(Arrays.copyOf(odd, odd.length + 1), (byte[]) fragments.get(1));
        }
    }

    @Test(expected = IOException.class)
    public void rejectsImageNoWriterAccepts() throws IOException {
        ImageConverter.encodeAsJPEG(new BufferedImage(4, 4, BufferedImage.TYPE_INT_ARGB));
    }
}
