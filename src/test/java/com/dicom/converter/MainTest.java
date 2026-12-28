package com.dicom.converter;

import org.dcm4che3.data.Attributes;
import org.dcm4che3.data.Tag;
import org.dcm4che3.data.UID;
import org.dcm4che3.io.DicomInputStream;
import org.dcm4che3.io.DicomOutputStream;
import org.junit.Rule;
import org.junit.Test;
import org.junit.rules.TemporaryFolder;

import java.io.File;
import java.io.IOException;
import java.nio.file.Files;

import static org.junit.Assert.assertEquals;

public class MainTest {

    @Rule
    public TemporaryFolder tmp = new TemporaryFolder();

    @Test
    public void convertsLosslessJpeg2000() throws IOException {
        writeLossless();
        assertEquals(0, run());
        assertConverted();
    }

    @Test
    public void badFileFailsTheRunButNotTheOtherFiles() throws IOException {
        Files.write(tmp.newFile("bad.dcm").toPath(), "not dicom".getBytes());
        writeLossless();
        assertEquals(1, run());
        assertConverted();
    }

    @Test
    public void badArgumentsFail() {
        assertEquals(1, Main.run(new String[0]));
        assertEquals(1, Main.run(new String[]{new File(tmp.getRoot(), "missing").getPath()}));
    }

    private int run() {
        return Main.run(new String[]{tmp.getRoot().getPath()});
    }

    // The sample relabelled as Lossless: only the transfer syntax decides whether Main converts it
    private void writeLossless() throws IOException {
        Attributes ds;
        try (DicomInputStream dis = new DicomInputStream(new File("img/test_jpeg2000.dcm"))) {
            ds = dis.readDataset(-1, -1);
        }
        try (DicomOutputStream dos = new DicomOutputStream(tmp.newFile("good.dcm"))) {
            dos.writeDataset(ds.createFileMetaInformation(UID.JPEG2000Lossless), ds);
        }
    }

    private void assertConverted() throws IOException {
        Attributes out = DicomProcessor.readDicomFile(new File(tmp.getRoot(), "processed/good.dcm"));
        assertEquals(UID.JPEGBaseline8Bit, out.getString(Tag.TransferSyntaxUID));
    }
}
