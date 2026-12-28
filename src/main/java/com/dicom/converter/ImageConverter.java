package com.dicom.converter;

import com.github.jaiimageio.jpeg2000.impl.J2KImageReaderSpi;
import org.dcm4che3.data.Attributes;
import org.dcm4che3.data.Fragments;
import org.dcm4che3.data.Tag;

import javax.imageio.ImageIO;
import javax.imageio.ImageReader;
import javax.imageio.stream.ImageInputStream;
import javax.imageio.stream.MemoryCacheImageInputStream;
import java.awt.image.BufferedImage;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.IOException;

/**
 * Converts JPEG 2000 to Standard JPEG
 *
 * @author tdiprima
 */
public class ImageConverter {

    // Decode JPEG 2000 to a BufferedImage; rejects layouts the single-image, 8-bit JPEG output cannot represent
    public static BufferedImage decodeJPEG2000(Attributes attrs) throws IOException {
        requireSupportedLayout(attrs);

        // Name the pure-Java reader: ImageIO lookup can pick dcm4che's reader, which needs a native OpenCV library
        ImageReader reader = new J2KImageReaderSpi().createReaderInstance();
        BufferedImage image;
        try (ImageInputStream in = new MemoryCacheImageInputStream(new ByteArrayInputStream(joinFragments(attrs)))) {
            reader.setInput(in);
            image = reader.read(0);
        } finally {
            reader.dispose();
        }

        if (image.getType() != BufferedImage.TYPE_BYTE_GRAY
                || image.getHeight() != attrs.getInt(Tag.Rows, 0)
                || image.getWidth() != attrs.getInt(Tag.Columns, 0)) {
            throw new IOException("Decoded image does not match the DICOM pixel attributes");
        }
        return image;
    }

    private static void requireSupportedLayout(Attributes attrs) throws IOException {
        int frames = attrs.getInt(Tag.NumberOfFrames, 1);
        if (frames != 1) {
            throw new IOException("Unsupported frame count: " + frames);
        }
        String photometric = attrs.getString(Tag.PhotometricInterpretation);
        if (attrs.getInt(Tag.SamplesPerPixel, 0) != 1
                || !("MONOCHROME1".equals(photometric) || "MONOCHROME2".equals(photometric))) {
            throw new IOException("Unsupported color layout: " + photometric);
        }
        int allocated = attrs.getInt(Tag.BitsAllocated, 0);
        int stored = attrs.getInt(Tag.BitsStored, 0);
        if (allocated != 8 || stored != 8 || attrs.getInt(Tag.PixelRepresentation, 0) != 0) {
            throw new IOException("Unsupported bit depth (need unsigned 8-bit): allocated=" + allocated
                    + ", stored=" + stored);
        }
    }

    // One frame may span several fragments; item 0 is the Basic Offset Table
    private static byte[] joinFragments(Attributes attrs) throws IOException {
        Object pixelData = attrs.getValue(Tag.PixelData);
        if (!(pixelData instanceof Fragments)) {
            throw new IOException("Pixel data is missing or not encapsulated");
        }
        Fragments fragments = (Fragments) pixelData;
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        for (int i = 1; i < fragments.size(); i++) {
            out.write((byte[]) fragments.get(i));
        }
        return out.toByteArray();
    }

    // Encode a BufferedImage as standard JPEG
    public static byte[] encodeAsJPEG(BufferedImage image) throws IOException {
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        if (!ImageIO.write(image, "JPEG", out)) {
            throw new IOException("No JPEG writer accepts this image type");
        }
        return out.toByteArray();
    }
}
