package com.dicom.converter;

import org.dcm4che3.data.Attributes;
import org.dcm4che3.data.Tag;
import org.dcm4che3.data.VR;
import org.junit.Before;
import org.junit.Test;

import java.awt.image.BufferedImage;
import java.io.File;
import java.io.IOException;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertThrows;
import static org.junit.Assert.assertTrue;

public class ImageConverterTest {

    private Attributes attrs;

    @Before
    public void readSample() throws IOException {
        attrs = DicomProcessor.readDicomFile(new File("img/test_jpeg2000.dcm"));
    }

    @Test
    public void decodesSample() throws IOException {
        BufferedImage image = ImageConverter.decodeJPEG2000(attrs);
        assertEquals(256, image.getWidth());
        assertEquals(256, image.getHeight());
        assertEquals(BufferedImage.TYPE_BYTE_GRAY, image.getType());
    }

    @Test
    public void rejectsMultiFrame() {
        attrs.setInt(Tag.NumberOfFrames, VR.IS, 10);
        assertRejected("frame count");
    }

    @Test
    public void rejectsColor() {
        attrs.setInt(Tag.SamplesPerPixel, VR.US, 3);
        attrs.setString(Tag.PhotometricInterpretation, VR.CS, "YBR_RCT");
        assertRejected("color layout");
    }

    @Test
    public void rejectsHighBitDepth() {
        attrs.setInt(Tag.BitsAllocated, VR.US, 16);
        attrs.setInt(Tag.BitsStored, VR.US, 12);
        assertRejected("bit depth");
    }

    @Test
    public void rejectsSizeMismatch() {
        attrs.setInt(Tag.Rows, VR.US, 128);
        assertRejected("does not match");
    }

    private void assertRejected(String reason) {
        IOException e = assertThrows(IOException.class, () -> ImageConverter.decodeJPEG2000(attrs));
        assertTrue(e.getMessage(), e.getMessage().contains(reason));
    }
}
