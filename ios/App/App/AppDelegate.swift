import UIKit
import Capacitor

@UIApplicationMain
class AppDelegate: UIResponder, UIApplicationDelegate {

    var window: UIWindow?

    func application(_ application: UIApplication, didFinishLaunchingWithOptions launchOptions: [UIApplication.LaunchOptionsKey: Any]?) -> Bool {
        SesKoruyucu.shared.baslat() // ses koruyucu: arka plandan dönünce ses geri gelsin
        application.isIdleTimerDisabled = true // ekran uyanık kalsın (maç izlerken kararmasın)
        // Override point for customization after application launch.
        return true
    }

    func applicationWillResignActive(_ application: UIApplication) {
        // Sent when the application is about to move from active to inactive state. This can occur for certain types of temporary interruptions (such as an incoming phone call or SMS message) or when the user quits the application and it begins the transition to the background state.
        // Use this method to pause ongoing tasks, disable timers, and invalidate graphics rendering callbacks. Games should use this method to pause the game.
    }

    func applicationDidEnterBackground(_ application: UIApplication) {
        // Use this method to release shared resources, save user data, invalidate timers, and store enough application state information to restore your application to its current state in case it is terminated later.
        // If your application supports background execution, this method is called instead of applicationWillTerminate: when the user quits.
    }

    func applicationWillEnterForeground(_ application: UIApplication) {
        // Called as part of the transition from the background to the active state; here you can undo many of the changes made on entering the background.
    }

    func applicationDidBecomeActive(_ application: UIApplication) {
        application.isIdleTimerDisabled = true
        // Restart any tasks that were paused (or not yet started) while the application was inactive. If the application was previously in the background, optionally refresh the user interface.
    }

    func applicationWillTerminate(_ application: UIApplication) {
        // Called when the application is about to terminate. Save data if appropriate. See also applicationDidEnterBackground:.
    }

    func application(_ app: UIApplication, open url: URL, options: [UIApplication.OpenURLOptionsKey: Any] = [:]) -> Bool {
        // Called when the app was launched with a url. Feel free to add additional processing here,
        // but if you want the App API to support tracking app url opens, make sure to keep this call
        return ApplicationDelegateProxy.shared.application(app, open: url, options: options)
    }

    func application(_ application: UIApplication, continue userActivity: NSUserActivity, restorationHandler: @escaping ([UIUserActivityRestoring]?) -> Void) -> Bool {
        // Called when the app was launched with an activity, including Universal Links.
        // Feel free to add additional processing here, but if you want the App API to support
        // tracking app url opens, make sure to keep this call
        return ApplicationDelegateProxy.shared.application(application, continue: userActivity, restorationHandler: restorationHandler)
    }

}


// MARK: Mr. Anduv! ses koruyucu başı (22 Kas 2026; kaynak: emreanduv/kervan-yolu)
// Arka plandan (başka uygulama, bildirim, kilit ekranı, arama) dönünce ses geri gelsin.
// Bildirim tabanlı: sahne (SceneDelegate) yaşam döngüsünde applicationDidBecomeActive çağrılmadığı için.
import AVFoundation
import WebKit
// v4 (16 Ara 2026, G140): dışarıda müzik (Spotify, YouTube) çalıyorsa web'e bildirir; oyun müziğini susturur, efektler karışarak çalar.
final class SesKoruyucu: NSObject {
    static let shared = SesKoruyucu()
    private var basladi = false
    func baslat() {
        guard !basladi else { return }
        basladi = true
        oturumuAc()
        webeDisSes()
        let nc = NotificationCenter.default
        nc.addObserver(self, selector: #selector(dondu), name: UIApplication.didBecomeActiveNotification, object: nil)
        nc.addObserver(self, selector: #selector(dondu), name: UIApplication.willEnterForegroundNotification, object: nil)
        nc.addObserver(self, selector: #selector(dondu), name: AVAudioSession.mediaServicesWereResetNotification, object: nil)
        nc.addObserver(self, selector: #selector(kesinti(_:)), name: AVAudioSession.interruptionNotification, object: nil)
        nc.addObserver(self, selector: #selector(disSesDegisti), name: AVAudioSession.silenceSecondaryAudioHintNotification, object: nil)
    }
    // Dışarıda (başka uygulamada) ses çalıyor mu? (G140 kendi müziğinle oyna)
    // v5.1 (19 Ara 2026): yalnız secondaryAudioShouldBeSilencedHint. isOtherAudioPlaying karışan her seste
    // (oyunun kendi web sesi, sistem sesleri) "evet" deyip takılıyordu; oyun müziği susuyordu (Malazgirt 2.5.3).
    func disSesVar() -> Bool {
        return AVAudioSession.sharedInstance().secondaryAudioShouldBeSilencedHint
    }
    private var sonDisSes: Bool? = nil
    private var denetimSaati: Timer? = nil
    @objc func disSesDegisti() { webeDisSes() }
    func webeDisSes() {
        for gecikme in [0.0, 0.8, 2.5] {
            DispatchQueue.main.asyncAfter(deadline: .now() + gecikme) { self.disSesGonder(zorla: true) }
        }
        // Uygulama açıkken değer takılı kalmasın: 2 sn'de bir bakılır, yalnız değişince web'e gönderilir
        if denetimSaati == nil {
            denetimSaati = Timer.scheduledTimer(withTimeInterval: 2.0, repeats: true) { [weak self] _ in
                guard UIApplication.shared.applicationState == .active else { return }
                self?.disSesGonder(zorla: false)
            }
        }
    }
    private func disSesGonder(zorla: Bool) {
        let d = disSesVar()
        if !zorla && d == sonDisSes { return }
        sonDisSes = d
        let v = d ? "true" : "false"
        webViews().forEach { $0.evaluateJavaScript("window.sesKurtarDisSes&&window.sesKurtarDisSes(\(v))", completionHandler: nil) }
    }
    func oturumuAc() {
        let o = AVAudioSession.sharedInstance()
        try? o.setCategory(.playback, mode: .default, options: [.mixWithOthers])
        try? o.setActive(true)
    }
    @objc func dondu() {
        UIApplication.shared.isIdleTimerDisabled = true // ekran uyanık kalsın
        oturumuAc()
        webeDisSes()
        webeHaberVer()
    }
    @objc func kesinti(_ n: Notification) {
        guard let v = n.userInfo?[AVAudioSessionInterruptionTypeKey] as? UInt,
              let t = AVAudioSession.InterruptionType(rawValue: v), t == .ended else { return }
        dondu()
    }
    private func webViews() -> [WKWebView] {
        var sonuc: [WKWebView] = []
        func tara(_ vc: UIViewController?) {
            guard let vc = vc else { return }
            if let b = vc as? CAPBridgeViewController, let w = b.bridge?.webView, !sonuc.contains(where: { $0 === w }) { sonuc.append(w) }
            vc.children.forEach { tara($0) }
            tara(vc.presentedViewController)
        }
        var pencereler: [UIWindow] = []
        for s in UIApplication.shared.connectedScenes { if let ws = s as? UIWindowScene { pencereler += ws.windows } }
        if let w = UIApplication.shared.delegate?.window ?? nil { pencereler.append(w) }
        pencereler.forEach { tara($0.rootViewController) }
        return sonuc
    }
    func webeHaberVer() {
        for gecikme in [0.25, 1.0] {
            DispatchQueue.main.asyncAfter(deadline: .now() + gecikme) {
                self.webViews().forEach { $0.evaluateJavaScript("window.sesKurtar&&window.sesKurtar()", completionHandler: nil) }
            }
        }
    }
}
// MARK: Mr. Anduv! ses koruyucu sonu

// MARK: Mr. Anduv! eşitleme (G84) başı
// Kayıtlar iCloud anahtar-değer deposunda, kullanıcının kendi Apple hesabında. JS tarafı: esitle.js.
// Sunucu yok; geliştirici hiçbir veriyi görmez.
import Capacitor
@objc(EsitlePlugin)
public class EsitlePlugin: CAPPlugin, CAPBridgedPlugin {
    public let identifier = "EsitlePlugin"
    public let jsName = "Esitle"
    public let pluginMethods: [CAPPluginMethod] = [
        CAPPluginMethod(name: "oku", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "yaz", returnType: CAPPluginReturnPromise)
    ]
    private let kv = NSUbiquitousKeyValueStore.default

    override public func load() {
        NotificationCenter.default.addObserver(self, selector: #selector(disaridanDegisti(_:)),
            name: NSUbiquitousKeyValueStore.didChangeExternallyNotification, object: kv)
        kv.synchronize()
    }

    @objc func disaridanDegisti(_ n: Notification) {
        let anahtarlar = (n.userInfo?[NSUbiquitousKeyValueStoreChangedKeysKey] as? [String]) ?? []
        notifyListeners("degisti", data: ["anahtarlar": anahtarlar])
    }

    // Boş liste: depodaki bütün anahtarlar
    @objc func oku(_ call: CAPPluginCall) {
        kv.synchronize()
        var d: [String: Any] = [:]
        let liste = call.getArray("anahtarlar", String.self) ?? []
        if liste.isEmpty {
            for (k, v) in kv.dictionaryRepresentation { if let s = v as? String { d[k] = s } }
        } else {
            for k in liste { if let v = kv.string(forKey: k) { d[k] = v } }
        }
        call.resolve(["degerler": d, "icloud": FileManager.default.ubiquityIdentityToken != nil])
    }

    @objc func yaz(_ call: CAPPluginCall) {
        for (k, v) in call.getObject("degerler") ?? [:] { if let s = v as? String { kv.set(s, forKey: k) } }
        kv.synchronize()
        call.resolve()
    }
}

// "Bunlara da göz atın" (Pazarlama Defteri P06): kart dokununca oyundan çıkmadan App Store sayfası. JS: vitrin.js
import StoreKit
@objc(VitrinPlugin)
public class VitrinPlugin: CAPPlugin, CAPBridgedPlugin, SKStoreProductViewControllerDelegate {
    public let identifier = "VitrinPlugin"
    public let jsName = "Vitrin"
    public let pluginMethods: [CAPPluginMethod] = [
        CAPPluginMethod(name: "goster", returnType: CAPPluginReturnPromise)
    ]
    private var yukleniyor = false

    // Önce sayfa yüklenir, sonra gösterilir; yüklenemezse JS App Store'u dışarıda açar.
    @objc func goster(_ call: CAPPluginCall) {
        guard let s = call.getString("id"), let no = Int(s) else { call.reject("kimlik yok"); return }
        DispatchQueue.main.async {
            guard !self.yukleniyor, let vc = self.bridge?.viewController else { call.reject("meşgul"); return }
            self.yukleniyor = true
            let sayfa = SKStoreProductViewController()
            sayfa.delegate = self
            sayfa.loadProduct(withParameters: [SKStoreProductParameterITunesItemIdentifier: NSNumber(value: no)]) { tamam, _ in
                DispatchQueue.main.async {
                    self.yukleniyor = false
                    if tamam { vc.present(sayfa, animated: true); call.resolve() } else { call.reject("yüklenemedi") }
                }
            }
        }
    }

    public func productViewControllerDidFinish(_ viewController: SKStoreProductViewController) {
        viewController.dismiss(animated: true)
    }
}

class AnaViewController: CAPBridgeViewController {
    override open func capacitorDidLoad() {
        bridge?.registerPluginInstance(EsitlePlugin())
        bridge?.registerPluginInstance(VitrinPlugin())
    }
}
// MARK: Mr. Anduv! eşitleme (G84) sonu
