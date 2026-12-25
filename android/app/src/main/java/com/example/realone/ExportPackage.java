package com.example.realone;

import android.content.Context;

import java.io.BufferedInputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.util.zip.ZipEntry;
import java.util.zip.ZipOutputStream;

/** Builds the self-contained handoff without modifying the archived renderer. */
final class ExportPackage {
    private ExportPackage() {}

    static File create(Context context, String cameraJson) throws IOException {
        File directory = new File(context.getFilesDir(), "exports");
        if (!directory.exists() && !directory.mkdirs()) {
            throw new IOException("Could not create exports directory");
        }
        File output = new File(directory, "gargantua-colab-package.zip");
        try (ZipOutputStream zip = new ZipOutputStream(new FileOutputStream(output))) {
            writeText(zip, "camera-project.json", cameraJson);
            writeAsset(zip, context, "colab/render_camera.py", "render_camera.py");
            writeAsset(zip, context, "colab/camera_project.py", "camera_project.py");
            writeAsset(zip, context, "colab/Realone_Render.ipynb", "Realone_Render.ipynb");
            writeAsset(zip, context, "colab/README.txt", "README.txt");
            copyAsset(zip, context, "modify-black-hole-animation-effects.zip",
                    "modify-black-hole-animation-effects.zip");
        }
        return output;
    }

    private static void writeAsset(ZipOutputStream zip, Context context, String asset, String name)
            throws IOException {
        try (InputStream input = new BufferedInputStream(context.getAssets().open(asset))) {
            copyEntry(zip, name, input);
        }
    }

    private static void copyAsset(ZipOutputStream zip, Context context, String asset, String name)
            throws IOException {
        try (InputStream input = new BufferedInputStream(context.getAssets().open(asset))) {
            copyEntry(zip, name, input);
        }
    }

    private static void writeText(ZipOutputStream zip, String name, String text) throws IOException {
        zip.putNextEntry(new ZipEntry(name));
        zip.write(text.getBytes(StandardCharsets.UTF_8));
        zip.closeEntry();
    }

    private static void copyEntry(ZipOutputStream zip, String name, InputStream input) throws IOException {
        zip.putNextEntry(new ZipEntry(name));
        byte[] buffer = new byte[16 * 1024];
        int count;
        while ((count = input.read(buffer)) != -1) {
            zip.write(buffer, 0, count);
        }
        zip.closeEntry();
    }
}
