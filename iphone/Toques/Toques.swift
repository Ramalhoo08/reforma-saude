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
  func parecido(_ r: String) -> Bool {
    let e = safari.descendants(matching: .any).matching(NSPredicate(format: "label BEGINSWITH[c] %@ OR identifier CONTAINS[c] %@", r, r)).firstMatch; guard e.exists else { return false }
    print("TOCA parecido: \(e.label) [\(e.identifier)] \(e.frame)"); e.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap(); return true
  }
  func abreNoSafari(_ caminho: String) { XCUIDevice.shared.system.open(URL(string: "http://localhost:8000/\(caminho)")!); _ = safari.wait(for: .runningForeground, timeout: 40); sleep(6) }
  func instala(_ v: String) {
    abreNoSafari(v + "/"); for _ in 0..<40 { if vermelho(0.5, 0.125) < 120 { break }; sleep(1) }; sleep(3); foto("\(v)_0_safari")
    for vez in 1...4 {
      toca(safari, ["MoreMenuButton", "More", "PageFormatMenuButton", "Page Menu"], "\(v)_menu"); sleep(2); foto("\(v)_menu\(vez)"); if vez == 1 { arvore("\(v)_menu", safari) }
      if toca(safari, ["Share", "ShareButton", "Share…", "Share..."], "\(v)_compartilhar\(vez)", 6) || parecido("Share") { break } else if vez == 4 { return }
      if let x = acha(safari, ["Close", "Done", "Cancel"]) { x.tap() } else { casa.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.08)).tap() }; sleep(2)
    }
    sleep(3)
    if acha(safari, ["Add to Home Screen"]) == nil { foto("\(v)_folha"); toca(safari, ["View More", "More"], "\(v)_ver_mais"); sleep(2) }
    for _ in 0..<5 { if let e = acha(safari, ["Add to Home Screen"]), e.isHittable { break }; safari.swipeUp(); sleep(1) }
    guard toca(safari, ["Add to Home Screen"], "\(v)_adicionar") else { return }
    sleep(3); foto("\(v)_1_adicionar")
    guard toca(safari, ["Add"], "\(v)_confirma") else { return }
    sleep(4); foto("\(v)_2_casa")
  }
  // Cor de um ponto da tela, para saber se o app já apareceu
  func vermelho(_ fx: Double, _ fy: Double) -> UInt8 {
    let img = XCUIScreen.main.screenshot().image.cgImage!, d = UnsafeMutablePointer<UInt8>.allocate(capacity: 4); defer { d.deallocate() }
    let c = CGContext(data: d, width: 1, height: 1, bitsPerComponent: 8, bytesPerRow: 4, space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
    c.draw(img, in: CGRect(x: -fx * Double(img.width), y: -(1 - fy) * Double(img.height), width: Double(img.width), height: Double(img.height))); return d[0]
  }
  func abre(_ v: String) -> Bool {
    for _ in 0..<3 {
      XCUIDevice.shared.press(.home); sleep(2); XCUIDevice.shared.press(.home); sleep(2)
      for _ in 0..<3 {
        let i = casa.icons[v].firstMatch; for _ in 0..<6 { if i.exists && i.isHittable { break }; usleep(400_000) }
        if i.exists && i.isHittable { i.tap(); sleep(4); for _ in 0..<25 { if vermelho(0.5, 0.125) < 120 { break }; sleep(1) }; sleep(4); return true }
        casa.swipeLeft(); sleep(1)
      }
    }
    print("FALTA icone \(v)"); foto("falta_\(v)_icone"); arvore("falta_\(v)_icone", casa); return false
  }
  func arrasta(_ de: Double, _ ate: Double, _ vel: Double, _ segura: Double) {
    let p = { (y: Double) in self.casa.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: y)) }
    p(de).press(forDuration: 0.03, thenDragTo: p(ate), withVelocity: XCUIGestureVelocity(rawValue: vel), thenHoldForDuration: segura)
  }
  // Pede fotos a quem está de fora: com o dedo segurando a tela, o próprio teste fica parado
  func deFora(_ n: String, _ gesto: () -> Void) { FileManager.default.createFile(atPath: "/tmp/pede_\(n)", contents: nil); gesto() }
  func aba(_ i: Int) { let f = casa.frame; casa.coordinate(withNormalizedOffset: .zero).withOffset(CGVector(dx: 16 + (f.width - 32) / 5 * (Double(i) + 0.5), dy: f.height - 54)).tap() }
  func carregou() { for _ in 0..<150 { if vermelho(0.97, 0.40) < 120 { break }; sleep(1) }; sleep(3) }  // com as notícias na tela, a faixa azul do Início passa daqui
  func toque(_ x: Double, _ y: Double) { casa.coordinate(withNormalizedOffset: CGVector(dx: x, dy: y)).tap() }
  func teclado() { for _ in 0..<20 { if vermelho(0.80, 0.89) < 60 { break }; sleep(1) }; sleep(2) }  // espera a tecla azul de busca
  func testTudo() {
    let grupo = (ProcessInfo.processInfo.environment["GRUPO"] ?? "vc").split(separator: ",").map { "d" + $0.suffix(1) }
    XCUIDevice.shared.appearance = .light
    abreNoSafari("troca")
    for v in grupo where abre(v) {
      let campo = v == "dg" ? 0.42 : 0.447, certo = { self.toque(0.893, 0.568); sleep(3) }  // o "certo" fecha o teclado
      carregou(); foto("\(v)_a_repouso")
      aba(1); sleep(3); toque(0.5, campo); teclado(); foto("\(v)_b_teclado")
      for _ in 0..<3 { toque(0.2, 0.817) }; sleep(3); foto("\(v)_c_digitado")
      certo(); foto("\(v)_d_fechado")
      toque(0.5, 0.38); sleep(4); toque(0.5, 0.943); teclado(); foto("\(v)_e_de_novo")  // o segundo toque dispensa a dica do teclado, se ela aparecer
      arrasta(0.5, 0.36, 300, 0.4); sleep(2); foto("\(v)_f_meio")
      for _ in 0..<3 { arrasta(0.5, 0.12, 900, 0.1) }; sleep(3); foto("\(v)_g_fim")
      certo(); foto("\(v)_h_fechado")
      aba(0); sleep(2); aba(1); sleep(3); toque(0.5, campo); teclado()
      for _ in 0..<9 { arrasta(0.5, 0.1, 2500, 0) }; sleep(3); foto("\(v)_i_fim_longa")
      arrasta(0.2, 0.5, 300, 0.4); sleep(2); foto("\(v)_j_volta")
      certo(); foto("\(v)_k_fechado")
    }
  }
}
