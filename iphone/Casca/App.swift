import SwiftUI
import WebKit
// Abre o app em tela cheia, como o ícone na tela de início
struct Pagina: UIViewRepresentable {
  func makeUIView(context: Context) -> WKWebView {
    let w = WKWebView(frame: .zero, configuration: WKWebViewConfiguration())
    w.scrollView.contentInsetAdjustmentBehavior = .never
    w.allowsBackForwardNavigationGestures = true
    w.load(URLRequest(url: URL(string: "http://localhost:8000/index.html")!))
    return w
  }
  func updateUIView(_ w: WKWebView, context: Context) {}
}
@main struct Casca: App { var body: some Scene { WindowGroup { Pagina().ignoresSafeArea() } } }
