import XCTest

// Walks through the steps of the install guide that a simulator can show: Settings, veigapunk.dev in Safari, and AltStore.
// Writes a screenshot and the accessibility tree after each step, with its time, to SHOTS_DIR.
final class GuideUITests: XCTestCase {
    private let out = URL(fileURLWithPath: ProcessInfo.processInfo.environment["SHOTS_DIR"] ?? "/tmp")

    override func setUp() { continueAfterFailure = true }

    private func mark(_ name: String, _ app: XCUIApplication) {
        let line = "\(Date().timeIntervalSince1970) \(name)\n"
        let log = out.appendingPathComponent("events.txt")
        if let handle = try? FileHandle(forWritingTo: log) { handle.seekToEndOfFile(); handle.write(line.data(using: .utf8)!); try? handle.close() }
        else { try? line.write(to: log, atomically: true, encoding: .utf8) }
        try? XCUIScreen.main.screenshot().pngRepresentation.write(to: out.appendingPathComponent("\(name).png"))
        try? app.debugDescription.write(to: out.appendingPathComponent("\(name).txt"), atomically: true, encoding: .utf8)
    }

    private func find(_ app: XCUIApplication, _ words: [String]) -> XCUIElement {
        let match = NSCompoundPredicate(orPredicateWithSubpredicates: words.map { NSPredicate(format: "label CONTAINS[c] %@", $0) })
        for query in [app.buttons, app.links, app.cells, app.staticTexts] {
            let found = query.matching(match).firstMatch
            if found.exists { return found }
        }
        return app.descendants(matching: .any).matching(match).firstMatch
    }

    @discardableResult private func press(_ app: XCUIApplication, _ words: String..., wait: Double = 8, swipes: Int = 0) -> Bool {
        var target = find(app, words)
        var left = swipes
        let end = Date().addingTimeInterval(wait)
        while !(target.exists && target.isHittable) {
            if left > 0 { app.swipeUp(velocity: .slow); left -= 1 } else if Date() > end { return false } else { usleep(300_000) }
            target = find(app, words)
        }
        sleep(1)
        target.tap()
        sleep(2)
        return true
    }

    func test1Settings() {
        let app = XCUIApplication(bundleIdentifier: "com.apple.Preferences")
        app.launch(); sleep(2); mark("settings", app)
        press(app, "General", "Geral", swipes: 2); mark("general", app)
        app.swipeUp(velocity: .slow); sleep(1); mark("general-end", app)
        press(app, "VPN"); mark("vpn", app)
        app.terminate(); app.launch(); sleep(1)
        press(app, "Privacy & Security", "Privacidade e Segurança", swipes: 5); mark("privacy", app)
        for _ in 0..<5 { app.swipeUp(velocity: .slow) }
        sleep(1); mark("privacy-end", app)
    }

    func test2Source() {
        let store = XCUIApplication(bundleIdentifier: ProcessInfo.processInfo.environment["STORE_ID"] ?? "io.altstore.AltStore")
        let board = XCUIApplication(bundleIdentifier: "com.apple.springboard")
        store.launch(); sleep(5); mark("store-first", store)
        for word in ["Allow", "Permitir", "Not Now", "Got it"] { press(board, word, wait: 1); press(store, word, wait: 1) }
        mark("store", store)
        let safari = XCUIApplication(bundleIdentifier: "com.apple.mobilesafari")
        safari.launch(); sleep(3)
        press(safari, "Continue", "Continuar", wait: 2)
        safari.open(URL(string: "https://veigapunk.dev/")!); sleep(8); mark("site", safari)
        press(safari, "ios 25", "ios", wait: 3); mark("site-ios", safari)
        press(safari, "Add to AltStore", swipes: 12); mark("site-add", safari)
        for word in ["Open", "Abrir"] { press(safari, word, wait: 3); press(board, word, wait: 2) }
        sleep(4); mark("source", store)
        press(store, "ADD", wait: 6); mark("source-added", store)
        press(store, "Add Source", wait: 4); mark("source-confirmed", store)
        sleep(2)
        press(store, "Browse", wait: 4); mark("browse", store)
        press(store, "Sources", wait: 4); mark("sources", store)
        press(store, "VeigaPunk", wait: 4); mark("source-page", store)
        store.swipeUp(velocity: .slow); sleep(1); mark("source-apps", store)
        press(store, "View All", "All Apps", "Apps", wait: 3); mark("all-apps", store)
        store.swipeUp(velocity: .slow); sleep(1); mark("all-apps-more", store)
        press(store, "Bastion Afterdark", wait: 3, swipes: 8); mark("app-page", store)
        press(store, "FREE", "GET", wait: 4); sleep(3); mark("free", store)
        press(store, "Cancel", "Close", wait: 3)
        press(store, "My Apps", wait: 4); mark("my-apps", store)
        press(store, "Settings", wait: 4); mark("store-settings", store)
    }
}
