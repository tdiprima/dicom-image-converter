package com.dicom.converter;

import java.awt.image.BufferedImage;
import org.dcm4che3.data.Attributes;
import org.dcm4che3.data.UID;
import java.io.File;
import java.io.IOException;

/**
 * Processes All DICOM Files in a Directory
 *
 * @author tdiprima
 */
public class Main {

    public static void main(String[] args) {
        System.exit(run(args));
    }

    // Returns the process exit status: 0 only if no file failed
    static int run(String[] args) {
        if (args.length < 1) {
            System.out.println("Usage: java -jar dicom-image-converter.jar <directory>");
            return 1;
        }

        File directory = new File(args[0]);
        if (!directory.isDirectory()) {
            System.out.println("Provided path is not a directory.");
            return 1;
        }

        File outputDir = new File(directory, "processed");
        if (!outputDir.exists()) {
            outputDir.mkdirs();
        }

        int status = 0;
        for (File file : directory.listFiles((dir, name) -> name.toLowerCase().endsWith(".dcm"))) {
            try {
                System.out.println("Processing: " + file.getName());
                processDicomFile(file, outputDir);
            } catch (Exception e) {
                System.err.println("Failed to process " + file.getName() + ": " + e.getMessage());
                status = 1;
            }
        }
        return status;
    }

    private static void processDicomFile(File dicomFile, File outputDir) throws IOException {
        Attributes attributes = DicomProcessor.readDicomFile(dicomFile);
        String encoding = DicomProcessor.detectEncoding(attributes);

        if (UID.JPEG2000.equals(encoding) || UID.JPEG2000Lossless.equals(encoding)) {
            System.out.println("Detected JPEG 2000 encoding in: " + dicomFile.getName());

            // Decode JPEG 2000 and convert to standard JPEG
            BufferedImage rawImage = ImageConverter.decodeJPEG2000(attributes); // Decode JPEG 2000
            byte[] jpegData = ImageConverter.encodeAsJPEG(rawImage); // Encode as JPEG

            // Save updated DICOM file in outputDir
            File updatedDicomFile = new File(outputDir, dicomFile.getName());
            DicomMetadataUpdater.updateDicomWithJPEG(dicomFile, jpegData, updatedDicomFile);

            System.out.println("Converted and saved updated DICOM: " + updatedDicomFile.getAbsolutePath());
        } else {
            System.out.println("No conversion needed for: " + dicomFile.getName());
        }
    }

}
