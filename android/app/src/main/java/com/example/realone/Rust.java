package com.example.realone;

/** Native Rust camera-project validator/exporter. */
final class Rust {
    static {
        System.loadLibrary("realone_camera");
    }

    static native String exportCamera(String json, String directory);
}
