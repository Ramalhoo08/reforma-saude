import XCTest
// Instala o app pelo Safari, como uma pessoa faz, e fotografa o alto da tela no app instalado
final class Toques: XCTestCase {
  let safari = XCUIApplication(bundleIdentifier: "com.apple.mobilesafari"), casa = XCUIApplication(bundleIdentifier: "com.apple.springboard")
  override func setUp() { continueAfterFailure = true }
  func foto(_ n: String) { try? XCUIScreen.main.screenshot().pngRepresentation.write(to: URL(fileURLWithPath: "/tmp/resultado/\(n).png")) }
  func arvore(_ n: String, _ a: XCUIApplication) { try? a.debugDescription.write(toFile: "/tmp/resultado/\(n).txt", atomically: true, encoding: .utf8) }
  func acha(_ a: XCUIApplication, _ rotulos: [String]) -> XCUIElement? {
    for r in rotulos {
      let e = a.descendants(matching: .any).matching(NSPredicate(format: "label ==[c] %@ OR identifier ==[c] %@", r, r)).firstMatch
      if e.exists { return e }
    }
    return nil
  }
  @discardableResult func toca(_ a: XCUIApplication, _ rotulos: [String], _ passo: String, _ espera: Double = 15) -> Bool {
    let fim = Date().addingTimeInterval(espera)
    repeat {
      if let e = acha(a, rotulos) { print("TOCA \(passo): \(e.label) [\(e.identifier)] \(e.frame)"); e.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap(); return true }
      usleep(400_000)
    } while Date() < fim
    print("FALTA \(passo)"); foto("falta_\(passo)"); arvore("falta_\(passo)", a); return false
  }
  func abreNoSafari(_ caminho: String) { XCUIDevice.shared.system.open(URL(string: "http://localhost:8000/\(caminho)")!); _ = safari.wait(for: .runningForeground, timeout: 40); sleep(6) }
  func instala(_ v: String) {
    abreNoSafari(v + "/"); sleep(3); foto("\(v)_0_safari")
    guard toca(safari, ["MoreMenuButton", "PageMenuButton", "Page Menu", "More"], "\(v)_menu") else { return }
    sleep(1)
    guard toca(safari, ["Share", "ShareButton"], "\(v)_compartilhar") else { return }
    sleep(3)
    if acha(safari, ["Add to Home Screen"]) == nil { foto("\(v)_folha"); toca(safari, ["View More", "More"], "\(v)_ver_mais"); sleep(2) }
    for _ in 0..<5 { if let e = acha(safari, ["Add to Home Screen"]), e.isHittable { break }; safari.swipeUp(); sleep(1) }
    guard toca(safari, ["Add to Home Screen"], "\(v)_adicionar") else { return }
    sleep(3); foto("\(v)_1_adicionar")
    guard toca(safari, ["Add"], "\(v)_confirma") else { return }
    sleep(4); foto("\(v)_2_casa")
  }
  func abre(_ v: String) -> Bool {
    XCUIDevice.shared.press(.home); sleep(2)
    for _ in 0..<4 { let i = casa.icons[v].firstMatch; if i.exists && i.isHittable { i.tap(); sleep(9); return true }; casa.swipeLeft(); sleep(1) }
    print("FALTA icone \(v)"); foto("falta_\(v)_icone"); arvore("falta_\(v)_icone", casa); return false
  }
  func arrasta(_ de: Double, _ ate: Double, _ vel: Double, _ segura: Double) {
    let p = { (y: Double) in self.casa.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: y)) }
    p(de).press(forDuration: 0.03, thenDragTo: p(ate), withVelocity: XCUIGestureVelocity(rawValue: vel), thenHoldForDuration: segura)
  }
  func testTudo() {
    let grupo = (ProcessInfo.processInfo.environment["GRUPO"] ?? "va").split(separator: ",").map(String.init)
    XCUIDevice.shared.appearance = .light
    grupo.forEach(instala)
    abreNoSafari("troca"); foto("troca")
    for v in grupo where abre(v) {
      foto("\(v)_3_claro")
      arrasta(0.7, 0.35, 600, 0.3); sleep(2); foto("\(v)_4_rolado")
      XCUIDevice.shared.appearance = .dark; sleep(3); foto("\(v)_5_escuro"); XCUIDevice.shared.appearance = .light; sleep(1)
      for _ in 0..<5 { arrasta(0.8, 0.12, 3500, 0) }
      sleep(3); foto("\(v)_6_fim")
    }
  }
}
