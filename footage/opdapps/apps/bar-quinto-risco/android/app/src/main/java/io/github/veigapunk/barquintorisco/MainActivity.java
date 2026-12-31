package io.github.veigapunk.barquintorisco;

import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.pm.ApplicationInfo;
import android.graphics.Insets;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.view.ViewGroup;
import android.view.WindowInsets;
import android.webkit.RenderProcessGoneDetail;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;
import android.window.OnBackInvokedDispatcher;

import androidx.webkit.WebSettingsCompat;
import androidx.webkit.WebViewAssetLoader;
import androidx.webkit.WebViewFeature;

import java.io.ByteArrayInputStream;

/**
 * One WebView showing the app's bundled pages at https://appassets.androidplatform.net/.
 *
 * The app has no network permission: a request for anything that is not in the APK gets an empty 404, and a link to
 * another site opens in the browser. Back goes one page back first, then sends the app to the background, like Home.
 */
public final class MainActivity extends Activity {
    private static final String ASSET_HOST = WebViewAssetLoader.DEFAULT_DOMAIN;
    private static final String START_URL = "https://" + ASSET_HOST + "/app/index.html";
    /** Closes the open dialog of the page, if there is one; true when it did. */
    private static final String BACK = "(function(){try{var d=document.querySelector('dialog[open]');"
            + "if(d){d.close();return true;}return false;}catch(e){return false;}})()";

    private FrameLayout frame;
    private WebView webView;
    private WebViewAssetLoader assets;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        assets = new WebViewAssetLoader.Builder()
                .addPathHandler("/", new WebViewAssetLoader.AssetsPathHandler(this))
                .build();
        frame = new FrameLayout(this);
        frame.setBackgroundColor(getColor(R.color.paper));
        webView = createWebView();
        frame.addView(webView, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        setContentView(frame);
        if (Build.VERSION.SDK_INT >= 30) {
            // Android 15 and newer draw apps under the system bars: the page keeps clear of them and of the keyboard.
            getWindow().setDecorFitsSystemWindows(false);
            frame.setOnApplyWindowInsetsListener((view, insets) -> {
                Insets i = insets.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout() | WindowInsets.Type.ime());
                view.setPadding(i.left, i.top, i.right, i.bottom);
                return WindowInsets.CONSUMED;
            });
        }
        if (Build.VERSION.SDK_INT >= 33) {
            getOnBackInvokedDispatcher().registerOnBackInvokedCallback(OnBackInvokedDispatcher.PRIORITY_DEFAULT, this::goBack);
        }
        webView.loadUrl(START_URL);
    }

    @SuppressLint("SetJavaScriptEnabled")
    private WebView createWebView() {
        WebView.setWebContentsDebuggingEnabled((getApplicationInfo().flags & ApplicationInfo.FLAG_DEBUGGABLE) != 0);
        WebView view = new WebView(this);
        view.setBackgroundColor(getColor(R.color.paper));
        view.setVerticalScrollBarEnabled(false);
        view.setHorizontalScrollBarEnabled(false);

        WebSettings s = view.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setSupportMultipleWindows(false);
        s.setGeolocationEnabled(false);
        if (WebViewFeature.isFeatureSupported(WebViewFeature.ALGORITHMIC_DARKENING)) {
            WebSettingsCompat.setAlgorithmicDarkeningAllowed(s, false);
        }
        view.setWebChromeClient(new WebChromeClient());
        view.setWebViewClient(new PageClient());
        return view;
    }

    private final class PageClient extends WebViewClient {
        @Override
        public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest request) {
            Uri url = request.getUrl();
            String scheme = url.getScheme();
            if ("blob".equals(scheme) || "data".equals(scheme)) return null;
            WebResourceResponse response = isAppAsset(url) ? assets.shouldInterceptRequest(page(url)) : null;
            return response != null ? response
                    : new WebResourceResponse("text/plain", "utf-8", 404, "Not Found", null, new ByteArrayInputStream(new byte[0]));
        }

        @Override
        public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
            if (isAppAsset(request.getUrl())) return false;
            try {
                startActivity(new Intent(Intent.ACTION_VIEW, request.getUrl()));
            } catch (ActivityNotFoundException e) {
                // Nothing on this phone opens it: stay on the page.
            }
            return true;
        }

        @Override
        public boolean onRenderProcessGone(WebView view, RenderProcessGoneDetail detail) {
            // The renderer died (crash or memory pressure): start over with a fresh WebView.
            if (view == webView) {
                webView = null;
                frame.removeView(view);
                view.destroy();
                recreate();
            }
            return true;
        }
    }

    /** The address of a folder means its index.html, as on a web server. */
    private static Uri page(Uri url) {
        String path = url.getPath();
        return path == null || path.isEmpty() || path.endsWith("/")
                ? url.buildUpon().path((path == null || path.isEmpty() ? "/" : path) + "index.html").build() : url;
    }

    private static boolean isAppAsset(Uri url) {
        return "https".equals(url.getScheme()) && ASSET_HOST.equals(url.getHost());
    }

    private void goBack() {
        if (webView == null) {
            moveTaskToBack(true);
            return;
        }
        webView.evaluateJavascript(BACK, taken -> {
            if ("true".equals(taken) || isFinishing()) return;
            if (webView != null && webView.canGoBack()) webView.goBack();
            else moveTaskToBack(true);
        });
    }

    // Lint cannot see that newer versions are served by the callback registered in onCreate.
    @SuppressLint("GestureBackNavigation")
    @SuppressWarnings("deprecation")
    @Override
    public void onBackPressed() {
        // Android 12L and older; 13+ uses the OnBackInvokedCallback registered in onCreate.
        goBack();
    }

    @Override
    protected void onDestroy() {
        if (webView != null) {
            webView.destroy();
            webView = null;
        }
        super.onDestroy();
    }
}
