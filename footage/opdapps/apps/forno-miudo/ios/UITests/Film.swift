import XCTest

/// Opens the app from the home screen and walks through it as STEPS says, one step a line:
/// tap WORDS, go WORDS (a tap that makes WORDS go away, tried again when it did not), near X Y (hundredths of the screen), down N, up N, type WORDS, wait SECONDS, shot NAME.
/// Fails when something to tap is not there, so it is the smoke test of the app too.
final class Film: XCTestCase {
    private let env = ProcessInfo.processInfo.environment
    private let app = XCUIApplication()
    private let began = Date()

    private func mark(_ what: String) { print("FILM\t\(String(format: "%.2f", Date().timeIntervalSince1970))\t\(what)") }

    private func shot(_ name: String) {
        guard let folder = env["SHOTS_DIR"] else { return }
        try? XCUIScreen.main.screenshot().pngRepresentation.write(to: URL(fileURLWithPath: "\(folder)/\(name).png"))
    }

    private func find(_ words: String, exactly: Bool = false) -> XCUIElement? {
        for test in ["label == %@", "label BEGINSWITH[c] %@", "label CONTAINS[c] %@"].prefix(exactly ? 1 : 3) {
            let all = app.webViews.descendants(matching: .any).matching(NSPredicate(format: test, words)).allElementsBoundByIndex
            let screen = app.windows.firstMatch.frame
            if let hit = all.first(where: { $0.isHittable && screen.contains(CGPoint(x: $0.frame.midX, y: $0.frame.midY)) && !covered($0, on: screen) }) { return hit }
        }
        return nil
    }

    /// The bar at the bottom lies over the page and comes after it in the tree. What is under it counts as hittable, but a tap there presses the bar.
    private func covered(_ hit: XCUIElement, on screen: CGRect) -> Bool {
        let frame = hit.frame, label = hit.label
        let middle = CGPoint(x: frame.midX, y: frame.midY)
        guard middle.y > screen.minY + screen.height * 0.7, let page = try? app.webViews.firstMatch.snapshot() else { return false }
        var reached = false
        func walk(_ node: XCUIElementSnapshot) -> Bool {
            if !reached, node.label == label, node.frame == frame { reached = true; return false }
            if reached, node.elementType == .button, node.frame.insetBy(dx: 0, dy: -8).contains(middle) { return true }
            return node.children.contains(where: walk)
        }
        return walk(page)
    }

    func testFilm() {
        continueAfterFailure = true
        app.launch()
        XCTAssertTrue(app.webViews.firstMatch.waitForExistence(timeout: 60), "no page")
        sleep(12) // a cold simulator draws its first page late
        XCUIDevice.shared.press(.home)
        sleep(2)
        shot("home")
        let icon = XCUIApplication(bundleIdentifier: "com.apple.springboard").icons[env["APP_NAME"] ?? ""]
        mark("tap icon")
        if icon.waitForExistence(timeout: 5), icon.isHittable { icon.tap() } else { app.activate() }
        sleep(3)
        for (n, step) in (env["STEPS"] ?? "").split(separator: "\n").enumerated() {
            let word = step.split(separator: " ", maxSplits: 1).map(String.init)
            let more = word.count > 1 ? word[1] : ""
            mark(String(step))
            switch word[0] {
            case "tap":
                var hit = find(more)
                // Scrolling a page that is not drawn yet would carry the button away.
                for _ in 0 ..< 15 where hit == nil && app.webViews.staticTexts.count == 0 { sleep(2); hit = find(more) }
                for _ in 0 ..< 6 where hit == nil {
                    app.swipeUp(velocity: 500)
                    usleep(600_000)
                    hit = find(more)
                }
                XCTAssertNotNil(hit, "not on the screen: \(more)")
                hit?.tap()
                usleep(1_600_000)
            case "go":
                var hit = find(more)
                for _ in 0 ..< 4 where hit == nil { sleep(2); hit = find(more) }
                XCTAssertNotNil(hit, "not on the screen: \(more)")
                for _ in 0 ..< 4 {
                    guard let button = hit else { break }
                    button.tap()
                    usleep(1_400_000)
                    hit = find(more, exactly: true)
                }
                XCTAssertNil(hit, "still on the screen: \(more)")
            case "near":
                let at = more.split(separator: " ").compactMap { Double($0) }
                app.coordinate(withNormalizedOffset: CGVector(dx: at[0] / 100, dy: at[1] / 100)).tap()
                usleep(1_200_000)
            case "down", "up":
                for _ in 0 ..< (Int(more) ?? 1) {
                    if word[0] == "down" { app.swipeUp(velocity: 700) } else { app.swipeDown(velocity: 900) }
                    usleep(700_000)
                }
            case "type":
                app.typeText(more)
                sleep(1)
            case "wait":
                usleep(UInt32((Double(more) ?? 1) * 1_000_000))
            default: break
            }
            shot(String(format: "%02d-%@", n, word[0] == "shot" ? more : word[0]))
        }
        mark("end")
    }
}
