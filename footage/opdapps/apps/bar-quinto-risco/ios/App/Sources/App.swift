import UIKit
import UniformTypeIdentifiers
import WebKit

@main
final class AppDelegate: UIResponder, UIApplicationDelegate {}

final class SceneDelegate: UIResponder, UIWindowSceneDelegate {
    var window: UIWindow?

    func scene(_ scene: UIScene, willConnectTo session: UISceneSession, options: UIScene.ConnectionOptions) {
        guard let scene = scene as? UIWindowScene else { return }
        let window = UIWindow(windowScene: scene)
        window.rootViewController = PageController()
        self.window = window
        window.makeKeyAndVisible()
    }
}

/// Gives the page the files in the Web folder of the app, at site://app/. Nothing is ever read from the network.
final class WebFiles: NSObject, WKURLSchemeHandler {
    static let scheme = "site"
    private let root = Bundle.main.bundleURL.appendingPathComponent("Web", isDirectory: true).standardizedFileURL

    func webView(_ webView: WKWebView, start task: WKURLSchemeTask) {
        guard let url = task.request.url else { return }
        var file = root.appendingPathComponent(url.path.isEmpty ? "/" : url.path).standardizedFileURL
        if url.path.isEmpty || url.path.hasSuffix("/") { file.appendPathComponent("index.html") }
        let inside = file.path.hasPrefix(root.path + "/")
        let data = inside ? try? Data(contentsOf: file) : nil
        let type = UTType(filenameExtension: file.pathExtension)?.preferredMIMEType ?? "application/octet-stream"
        let kind = ["js": "text/javascript", "mjs": "text/javascript", "webmanifest": "application/manifest+json"][file.pathExtension] ?? type
        let head = ["Content-Type": kind.hasPrefix("text/") ? kind + "; charset=utf-8" : kind,
                    "Content-Length": String(data?.count ?? 0), "Cache-Control": "no-cache"]
        task.didReceive(HTTPURLResponse(url: url, statusCode: data == nil ? 404 : 200, httpVersion: "HTTP/1.1", headerFields: head)!)
        task.didReceive(data ?? Data())
        task.didFinish()
    }

    func webView(_ webView: WKWebView, stop task: WKURLSchemeTask) {}
}

final class PageController: UIViewController, WKNavigationDelegate, WKUIDelegate {
    private var page: WKWebView!

    override func viewDidLoad() {
        super.viewDidLoad()
        view.backgroundColor = UIColor(named: "Paper")
        let setup = WKWebViewConfiguration()
        setup.setURLSchemeHandler(WebFiles(), forURLScheme: WebFiles.scheme)
        page = WKWebView(frame: .zero, configuration: setup)
        page.navigationDelegate = self
        page.uiDelegate = self
        page.isOpaque = false
        page.backgroundColor = view.backgroundColor
        page.scrollView.backgroundColor = view.backgroundColor
        page.scrollView.contentInsetAdjustmentBehavior = .never
        page.allowsBackForwardNavigationGestures = true
        page.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(page)
        let safe = view.safeAreaLayoutGuide
        NSLayoutConstraint.activate([
            page.topAnchor.constraint(equalTo: safe.topAnchor), page.bottomAnchor.constraint(equalTo: safe.bottomAnchor),
            page.leadingAnchor.constraint(equalTo: safe.leadingAnchor), page.trailingAnchor.constraint(equalTo: safe.trailingAnchor),
        ])
        page.load(URLRequest(url: URL(string: "\(WebFiles.scheme)://app/app/index.html")!))
    }

    override var preferredStatusBarStyle: UIStatusBarStyle { .darkContent }

    /// The app's own pages stay here; a link to another site opens in Safari.
    func webView(_ webView: WKWebView, decidePolicyFor action: WKNavigationAction, decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        guard let url = action.request.url, let scheme = url.scheme, !["site", "about", "blob", "data"].contains(scheme) else { return decisionHandler(.allow) }
        UIApplication.shared.open(url)
        decisionHandler(.cancel)
    }

    /// A link that asks for a new tab opens in place.
    func webView(_ webView: WKWebView, createWebViewWith configuration: WKWebViewConfiguration, for action: WKNavigationAction, windowFeatures: WKWindowFeatures) -> WKWebView? {
        webView.load(action.request)
        return nil
    }

    /// iOS ends the page's process when memory is short: load it again.
    func webViewWebContentProcessDidTerminate(_ webView: WKWebView) { webView.reload() }

    func webView(_ webView: WKWebView, runJavaScriptConfirmPanelWithMessage message: String, initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping (Bool) -> Void) {
        let ask = UIAlertController(title: nil, message: message, preferredStyle: .alert)
        ask.addAction(UIAlertAction(title: NSLocalizedString("Cancel", bundle: Bundle(for: UIApplication.self), comment: ""), style: .cancel) { _ in completionHandler(false) })
        ask.addAction(UIAlertAction(title: "OK", style: .default) { _ in completionHandler(true) })
        present(ask, animated: true)
    }

    func webView(_ webView: WKWebView, runJavaScriptAlertPanelWithMessage message: String, initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping () -> Void) {
        let tell = UIAlertController(title: nil, message: message, preferredStyle: .alert)
        tell.addAction(UIAlertAction(title: "OK", style: .default) { _ in completionHandler() })
        present(tell, animated: true)
    }
}
