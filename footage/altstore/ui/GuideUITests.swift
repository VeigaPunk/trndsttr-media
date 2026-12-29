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

    private func tapButton(_ app: XCUIApplication, _ labels: [String], wait: Double = 6) -> Bool {
        let query = app.buttons.matching(NSPredicate(format: "label IN[c] %@", labels))
        let end = Date().addingTimeInterval(wait)
        repeat {
            if let hit = query.allElementsBoundByIndex.last(where: { $0.isHittable }) { sleep(1); hit.tap(); sleep(2); return true }
            usleep(300_000)
        } while Date() < end
        return false
    }

    func test2Source() {
        let store = XCUIApplication(bundleIdentifier: ProcessInfo.processInfo.environment["STORE_ID"] ?? "io.altstore.AltStore")
        let board = XCUIApplication(bundleIdentifier: "com.apple.springboard")
        store.launch(); sleep(5)
        _ = tapButton(board, ["Allow", "Permitir"], wait: 3); mark("store", store)
        if ProcessInfo.processInfo.environment["WAY"] == "site" {
            let safari = XCUIApplication(bundleIdentifier: "com.apple.mobilesafari")
            safari.launch(); sleep(2)
            _ = tapButton(safari, ["Continue", "Continuar"], wait: 2)
            safari.open(URL(string: "https://veigapunk.dev/")!); sleep(8)
            for _ in 0..<3 where safari.otherElements["PopoverDismissRegion"].exists || safari.buttons["xmark.circle.fill"].exists {
                _ = tapButton(safari, ["Close", "Fechar"], wait: 2)
                if safari.otherElements["PopoverDismissRegion"].exists { safari.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.12)).tap(); sleep(1) }
            }
            mark("site", safari)
            safari.swipeUp(velocity: .slow); sleep(1); mark("site-ios", safari)
            press(safari, "Add to AltStore", wait: 4, swipes: 3); mark("site-add", safari)
            if !tapButton(safari, ["Open", "Abrir"], wait: 4) { _ = tapButton(board, ["Open", "Abrir"], wait: 3) }
        } else {
            store.open(URL(string: "altstore://source?url=https://veigapunk.dev/altstore.json")!); sleep(4)
        }
        sleep(4); mark("source", store)
        let confirm = ["Add Source"]
        // iOS 26 shows a plus in the navigation bar where older versions show ADD.
        func add() -> Bool {
            if tapButton(store, ["ADD", "plus"], wait: 5) { return true }
            let bar = store.navigationBars.buttons.allElementsBoundByIndex.filter { $0.isHittable }
            guard bar.count > 1, let last = bar.last else { return false }
            last.tap(); sleep(2); return true
        }
        if !add() {
            store.open(URL(string: "altstore://source?url=https://veigapunk.dev/altstore.json")!); sleep(6); mark("source-link", store)
            _ = add()
        }
        mark("source-added", store)
        _ = tapButton(store, confirm, wait: 4); sleep(2); mark("source-confirmed", store)
        _ = tapButton(store, ["Close", "Done", "OK", "Fechar"], wait: 1)
        if !tapButton(store, ["Sources", "Fontes"], wait: 3) { store.tabBars.buttons.element(boundBy: 1).tap(); sleep(2) }
        mark("sources", store)
        press(store, "VeigaPunk", wait: 4); mark("source-page", store)
        store.swipeUp(velocity: .slow); sleep(1); mark("source-apps", store)
        press(store, "View All", "Ver todos", "Ver tudo", wait: 3); mark("all-apps", store)
        store.swipeUp(velocity: .slow); sleep(1); mark("all-apps-more", store)
        let row = NSPredicate(format: "label MATCHES %@", "(Bluff Harbour|Usage Bar|Cluck Horizon|Margin & Mustard|Exa|Minerva)( by .*|\\n.*)?")
        for _ in 0..<3 {
            let hits = store.descendants(matching: .any).matching(row).allElementsBoundByIndex
            if let hit = hits.first(where: { $0.isHittable && $0.frame.minY > 130 }) { hit.tap(); break }
            store.swipeDown(velocity: .slow)
        }
        sleep(2); mark("app-page", store)
        let install = store.buttons.matching(NSPredicate(format: "label BEGINSWITH 'Install ' OR label IN[c] {'FREE', 'GET'}")).allElementsBoundByIndex
        install.first(where: { $0.isHittable })?.tap()
        sleep(3); mark("free", store)
        _ = tapButton(store, ["Cancel", "Close", "Cancelar", "Fechar"], wait: 2)
        store.terminate(); store.launch(); sleep(3)
        if !tapButton(store, ["My Apps", "Meus apps"], wait: 3) { store.tabBars.buttons.element(boundBy: 3).tap(); sleep(2) }
        mark("my-apps", store)
    }
}
