package com.example.realone;

import android.app.Activity;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.webkit.JavascriptInterface;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

import androidx.core.content.FileProvider;

import java.io.File;

/** Rust-powered Android shell for the camera editor and Colab handoff. */
public class MainActivity extends Activity {
    private WebView webView;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        WebView.setWebContentsDebuggingEnabled(BuildConfig.DEBUG);

        webView = new WebView(this);
        WebSettings settings = webView.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setAllowFileAccess(true);
        settings.setAllowFileAccessFromFileURLs(true);
        settings.setAllowUniversalAccessFromFileURLs(false);
        settings.setMediaPlaybackRequiresUserGesture(false);
        webView.setWebViewClient(new WebViewClient());
        webView.addJavascriptInterface(new RustBridge(), "RustBridge");
        setContentView(webView);
        webView.loadUrl("file:///android_asset/index.html");
    }

    /** Called by the local HTML editor; Rust validates and writes the JSON. */
    public class RustBridge {
        @JavascriptInterface
        public String exportCamera(String json) {
            try {
                File exports = new File(getFilesDir(), "exports");
                String result = Rust.exportCamera(json, exports.getAbsolutePath());
                if (result.startsWith("ERROR:")) return result;
                File packageFile = ExportPackage.create(MainActivity.this, json);
                share(packageFile);
                return "OK";
            } catch (Throwable error) {
                return "ERROR: " + error.getMessage();
            }
        }

        private void share(File file) {
            runOnUiThread(() -> {
                try {
                    Uri uri = FileProvider.getUriForFile(
                            MainActivity.this,
                            getPackageName() + ".fileprovider",
                            file
                    );
                    Intent share = new Intent(Intent.ACTION_SEND);
                    share.setType("application/zip");
                    share.putExtra(Intent.EXTRA_STREAM, uri);
                    share.putExtra(Intent.EXTRA_SUBJECT, "Gargantua Colab camera package");
                    share.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                    startActivity(Intent.createChooser(share, "Send camera package to Colab"));
                } catch (Throwable error) {
                    // The validated JSON and package remain in the app's exports directory.
                }
            });
        }
    }

    @Override
    protected void onPause() {
        if (webView != null) webView.onPause();
        super.onPause();
    }

    @Override
    protected void onResume() {
        super.onResume();
        if (webView != null) webView.onResume();
    }

    @Override
    protected void onDestroy() {
        if (webView != null) webView.destroy();
        super.onDestroy();
    }

    @Override
    public void onBackPressed() {
        if (webView != null && webView.canGoBack()) webView.goBack();
        else super.onBackPressed();
    }
}
