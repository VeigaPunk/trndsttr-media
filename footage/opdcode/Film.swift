import XCTest

/// Films OPD Code on an iPhone simulator. ios.sh puts it in the place of the app's own UI tests, and
/// starts and stops the recording named in REC_DIR/want. The key is entered while nothing records.
final class OpdCodeUITests: ScreenTests {
    private let env = ProcessInfo.processInfo.environment
    private var scene = "", began = Date()

    private func mark(_ what: String) {
        let line = "\(scene)\t\(String(format: "%.2f", Date().timeIntervalSince1970))\t\(what)\n"
        let url = URL(fileURLWithPath: env["REC_DIR"]! + "/marks.tsv")
        if let to = try? FileHandle(forWritingTo: url) { to.seekToEndOfFile(); to.write(line.data(using: .utf8)!); try? to.close() }
        else { try? line.write(to: url, atomically: true, encoding: .utf8) }
    }

    private func want(_ name: String) { try? name.write(toFile: env["REC_DIR"]! + "/want", atomically: true, encoding: .utf8) }

    private func rec(_ name: String) {
        stop()
        scene = name
        want(name)
        let on = env["REC_DIR"]! + "/on-" + name
        for _ in 0 ..< 60 where !FileManager.default.fileExists(atPath: on) { pause(0.25) }
        began = Date()
        mark("rec")
    }

    private func stop() {
        guard !scene.isEmpty else { return }
        mark("stop")
        want("")
        scene = ""
        pause(3)
    }

    override func tearDown() {
        stop()
        super.tearDown()
    }

    private func has(_ label: String) -> Bool {
        app.descendants(matching: .any).matching(NSPredicate(format: "label == %@", label)).firstMatch.exists
    }

    private func touch(_ element: XCUIElement) {
        let f = element.frame
        app.coordinate(withNormalizedOffset: .zero).withOffset(CGVector(dx: f.midX, dy: f.midY)).tap()
    }

    private func pick(_ model: String) {
        see("Search models", 30)
        pause(1)
        type(String(model.replacingOccurrences(of: "-1214", with: "")), into: "Search models")
        pause(1.5)
        let words = model.replacingOccurrences(of: ".", with: "\\.").replacingOccurrences(of: "-", with: ".")
        let rows = app.descendants(matching: .any).matching(NSPredicate(format: "label MATCHES[c] %@ AND NOT label CONTAINS[c] 'eco' AND NOT label CONTAINS[c] 'favourites'", ".*" + words + ".*"))
        XCTAssertTrue(rows.firstMatch.waitForExistence(timeout: 20), "no model \(model)")
        shot("models-" + model)
        mark("tap " + model)
        touch(rows.firstMatch)
        pause(1.5)
    }

    private func notices() {
        let allow = XCUIApplication(bundleIdentifier: "com.apple.springboard").buttons["Allow"]
        if allow.waitForExistence(timeout: 5) { allow.tap() }
    }

    /// Until the build is over, answering what it asks. The recording ends after `film` seconds.
    private func finish(film: TimeInterval, minutes: Double = 12) {
        let start = Date()
        var quiet = 0
        while Date().timeIntervalSince(start) < minutes * 60 {
            if !scene.isEmpty, Date().timeIntervalSince(start) > film { stop() }
            if has("Or write your own answer below.") {
                mark("question")
                shot("question")
                type(env["NOBODY"]!, into: "Your answer")
                touch(app.descendants(matching: .any).matching(NSPredicate(format: "label == 'Answer'")).firstMatch)
                pause(4)
                continue
            }
            if has("Stop") {
                quiet = 0
            } else if has("Continue") || has("Try again") {
                shot("pause")
                tap(has("Continue") ? "Continue" : "Try again")
                pause(4)
                quiet = 0
            } else {
                quiet += 1
                if quiet >= 4 { mark("done"); return }
            }
            pause(1.5)
        }
        shot("too-long")
        if has("Stop") { tap("Stop") }
    }

    private func ask(_ request: String, _ model: String, code: Bool) {
        if code { tap("Any code"); pause(1) }
        type(request, into: code ? "Describe a script" : "Describe a page")
        pause(1)
        mark("typed")
        shot("typed-\(code)")
        tap(has("Pick a model") ? "Pick a model" : "Model")
        pick(model)
        tap("Build it")
        mark("building")
        notices()
    }

    /// Presses the widest button of the page, which starts a game or starts it again. Says whether there was one.
    @discardableResult private func begin() -> Bool {
        let page = app.webViews.firstMatch
        let wide = (page.buttons.allElementsBoundByIndex + page.links.allElementsBoundByIndex).filter { button in
            let f = button.frame, said = button.label.lowercased()
            return f.width > 130 && f.height > 28 && f.height < 150 && !["sound", "som", "full screen", "mute", "music", "música"].contains { said.contains($0) }
        }.max { $0.frame.width * $0.frame.height < $1.frame.width * $1.frame.height }
        guard let wide else { return false }
        mark("tap " + wide.label)
        touch(wide)
        pause(1.2)
        return true
    }

    /// The button under the answer when XCTest can name it, the tab next to Chat when it cannot.
    private func open(_ name: String, tab: String) {
        let exact = app.buttons.matching(NSPredicate(format: "label == %@", name)).firstMatch
        let height = app.windows.firstMatch.frame.height
        if exact.waitForExistence(timeout: 4), exact.frame.midY > 130, exact.frame.midY < height - 90 {
            mark("tap \(name)")
            exact.tap()
        } else {
            mark("tap \(tab)")
            app.buttons.matching(NSPredicate(format: "label == %@", tab)).firstMatch.tap()
        }
    }

    func test1Key() {
        launch()
        see("Watch it get built", 90)
        pause(2)
        rec("start")
        pause(2)
        scroll(down: true)
        pause(1.5)
        scroll(down: false)
        pause(1.5)
        shot("first")
        stop()
        type(env["OPD_AMR_KEY"]!, into: "omp pass key")
        tap("Check key and start")
        // A simulator that has just started may not have its certificates ready.
        for _ in 0 ..< 5 where !find("What should we make?").waitForExistence(timeout: 25) {
            shot("key-again")
            tap("Check key and start")
        }
        see("What should we make?", 30)
        pause(2)
        rec("home")
        pause(2)
        shot("home")
        tap("Template")
        pause(2)
        for _ in 0 ..< 5 { scroll(down: true); pause(0.8) }
        shot("templates")
        tap("Back")
        pause(1)
        tap("Design system")
        pause(2)
        for _ in 0 ..< 5 { scroll(down: true); pause(0.8) }
        shot("systems")
        stop()
    }

    func test2Game() {
        launch(reset: false)
        see("What should we make?", 60)
        rec("game")
        ask(env["GAME"]!, env["KIMI"]!, code: false)
        finish(film: 50)
        shot("game-built")
        rec("play")
        open("See the page", tab: "Preview")
        pause(4)
        shot("game-page")
        tap("Full screen")
        pause(3)
        shot("game-full")
        let size = app.windows.firstMatch.frame
        func at(_ x: Double, _ y: Double) -> XCUICoordinate { app.coordinate(withNormalizedOffset: .zero).withOffset(CGVector(dx: size.width * x, dy: size.height * y)) }
        pause(2.5)
        begin()
        mark("play")
        for turn in 0 ..< 44 {
            let y = [0.35, 0.5, 0.42, 0.6, 0.3, 0.55][turn % 6], left = turn % 2 == 0
            at(left ? 0.08 : 0.92, y).press(forDuration: 0.01, thenDragTo: at(left ? 0.92 : 0.08, y + (turn % 3 == 0 ? 0.12 : -0.05)), withVelocity: 1400, thenHoldForDuration: 0)
            if turn == 8 || turn == 20 { mark("shot"); shot("playing-\(turn)") }
            // A lost round asks whether to go again.
            if turn % 9 == 8 { begin() }
        }
        pause(3)
        shot("game-end")
        stop()
    }

    func test3Code() {
        launch(reset: false)
        see("What should we make?", 60)
        rec("code")
        ask(env["CODE"]!, env["DEEPSEEK"]!, code: true)
        finish(film: 60)
        shot("code-built")
        rec("run")
        pause(2)
        open("Open it", tab: "Run")
        pause(3)
        shot("run-page")
        let run = app.webViews.firstMatch.buttons.firstMatch
        if run.waitForExistence(timeout: 20) { mark("tap run"); run.tap() }
        pause(12)
        shot("run-output")
        for _ in 0 ..< 4 { scroll(down: true); pause(0.8) }
        shot("run-end")
        tap("Code")
        pause(3)
        shot("code-files")
        stop()
    }

    func test4Usage() {
        launch(reset: false)
        see("What should we make?", 60)
        rec("projects")
        for _ in 0 ..< 3 { scroll(down: true); pause(0.8) }
        shot("projects")
        stop()
    }
}
