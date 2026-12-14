// Nutuk Salonu — saat: millî takvim (29 Ekim'e kalan gün, Cumhuriyet'in yaşı, millî günler, 10 Kasım saygı duruşu).
// Saat uygulaması ve kadran parçası aynı dosyayı kullanır. Bütün günler Türkiye saatine göredir.
// Kaynak tema: emreanduv/turkiye-yuzyil (Mr. Anduv! 1923). Görünüm FM2010 çizgisinde (Yaşam Rehberi saatiyle aynı).
import SwiftUI

enum Renk {
    static let zemin = Color(red: 0.08, green: 0.09, blue: 0.10)
    static let panel = Color(red: 0.94, green: 0.91, blue: 0.83)
    static let murekkep = Color(red: 0.12, green: 0.14, blue: 0.16)
    static let murekkep2 = Color(red: 0.37, green: 0.34, blue: 0.27)
    static let yesil = Color(red: 0.18, green: 0.49, blue: 0.27)
    static let altin = Color(red: 0.83, green: 0.63, blue: 0.09)
    static let sari = Color(red: 0.91, green: 0.78, blue: 0.40)
    static let kutu = Color(red: 0.16, green: 0.21, blue: 0.25)
    static let soluk = Color(red: 0.60, green: 0.64, blue: 0.67)
    /// Resmî bayrak kırmızısı
    static let al = Color(red: 227 / 255, green: 10 / 255, blue: 23 / 255)
}

/// Resmî Türk Bayrağı oranları (2893 sayılı Kanun ve Tüzüğü), R = dış çember yarıçapı:
/// iç çember 0.8R ve 0.25R kaymış; yıldızın çevrel çemberi 0.5R, bir ucu hilale bakar; iç çemberin ekseni direk tarafında
/// kestiği noktadan bu uca G/3 (Tüzük m.4/G) → yıldız merkezi 1.2833R uzakta.
enum AyYildizOran {
    static let icYaricap = 0.8, icKayma = 0.25, yildizKayma = 1.28333, yildizYaricap = 0.5
    static let genislik = 2.78333, ortaKayma = 0.391667
}

struct Hilal: Shape {
    func path(in r: CGRect) -> Path {
        let R = min(r.width, r.height) / 2
        let c = CGPoint(x: r.midX, y: r.midY)
        let dis = Path(ellipseIn: CGRect(x: c.x - R, y: c.y - R, width: 2 * R, height: 2 * R))
        let ri = R * AyYildizOran.icYaricap, cx = c.x + R * AyYildizOran.icKayma
        let ic = Path(ellipseIn: CGRect(x: cx - ri, y: c.y - ri, width: 2 * ri, height: 2 * ri))
        return dis.subtracting(ic)
    }
}

struct Yildiz: Shape {
    var donus: Double = 180
    func path(in r: CGRect) -> Path {
        let R = min(r.width, r.height) / 2, ic = R * 0.381966
        let c = CGPoint(x: r.midX, y: r.midY)
        var p = Path()
        for i in 0..<10 {
            let a = (donus + Double(i) * 36) * .pi / 180
            let rr = i % 2 == 0 ? R : ic
            let pt = CGPoint(x: c.x + rr * CGFloat(Foundation.cos(a)), y: c.y + rr * CGFloat(Foundation.sin(a)))
            if i == 0 { p.move(to: pt) } else { p.addLine(to: pt) }
        }
        p.closeSubpath()
        return p
    }
}

struct HilalYildiz: View {
    var renk: Color = Renk.al
    var yildizRengi: Color = .white
    var body: some View {
        GeometryReader { g in
            let R = min(g.size.width / AyYildizOran.genislik, g.size.height / 2)
            let ox = g.size.width / 2 - R * AyYildizOran.ortaKayma
            let oy = g.size.height / 2
            ZStack(alignment: .topLeading) {
                Hilal().fill(renk).frame(width: 2 * R, height: 2 * R).position(x: ox, y: oy)
                Yildiz().fill(yildizRengi).frame(width: R, height: R).position(x: ox + R * AyYildizOran.yildizKayma, y: oy)
            }
            .frame(width: g.size.width, height: g.size.height)
        }
    }
}

enum Dil: String, CaseIterable, Identifiable {
    case tr, en
    var id: String { rawValue }
    var ad: String { self == .tr ? "Türkçe" : "English" }
    /// Kadran parçası uygulamanın ayarını okuyamaz; cihazın diline bakar.
    static var cihaz: Dil { (Locale.preferredLanguages.first ?? "tr").hasPrefix("tr") ? .tr : .en }
}

struct MilliGun: Equatable {
    enum Tur { case bayram, anma }
    let ay: Int, gun: Int, tr: String, en: String, tur: Tur
    func ad(_ d: Dil) -> String { d == .tr ? tr : en }
}

enum MilliTakvim {
    static var istanbul: Calendar {
        var c = Calendar(identifier: .gregorian); c.timeZone = TimeZone(identifier: "Europe/Istanbul")!; return c
    }

    static let gunler: [MilliGun] = [
        MilliGun(ay: 3, gun: 12, tr: "İstiklal Marşı'nın Kabulü", en: "Adoption of the National Anthem", tur: .anma),
        MilliGun(ay: 3, gun: 18, tr: "Çanakkale Zaferi ve Şehitleri Anma Günü", en: "Çanakkale Victory and Martyrs' Day", tur: .anma),
        MilliGun(ay: 4, gun: 23, tr: "Ulusal Egemenlik ve Çocuk Bayramı", en: "National Sovereignty and Children's Day", tur: .bayram),
        MilliGun(ay: 5, gun: 19, tr: "Atatürk'ü Anma, Gençlik ve Spor Bayramı", en: "Commemoration of Atatürk, Youth and Sports Day", tur: .bayram),
        MilliGun(ay: 7, gun: 15, tr: "Demokrasi ve Millî Birlik Günü", en: "Democracy and National Unity Day", tur: .anma),
        MilliGun(ay: 8, gun: 30, tr: "Zafer Bayramı", en: "Victory Day", tur: .bayram),
        MilliGun(ay: 10, gun: 29, tr: "Cumhuriyet Bayramı", en: "Republic Day", tur: .bayram),
        MilliGun(ay: 11, gun: 10, tr: "Atatürk'ü Anma Günü", en: "Atatürk Memorial Day", tur: .anma),
    ]

    private static func gunFarki(_ simdi: Date, _ ay: Int, _ gun: Int) -> Int {
        let c = istanbul
        let bugun = c.startOfDay(for: simdi)
        let yil = c.component(.year, from: bugun)
        var hedef = c.date(from: DateComponents(year: yil, month: ay, day: gun))!
        if hedef < bugun { hedef = c.date(from: DateComponents(year: yil + 1, month: ay, day: gun))! }
        return c.dateComponents([.day], from: bugun, to: hedef).day ?? 0
    }

    /// 29 Ekim'e kalan gün; bugün 29 Ekim ise 0.
    static func bayramaKalanGun(_ simdi: Date = .now) -> Int { gunFarki(simdi, 10, 29) }

    /// Cumhuriyet'in yaşı (29 Ekim'de bir artar).
    static func cumhuriyetYasi(_ simdi: Date = .now) -> Int {
        let c = istanbul
        let y = c.component(.year, from: simdi), m = c.component(.month, from: simdi), d = c.component(.day, from: simdi)
        return y - 1923 - ((m > 10 || (m == 10 && d >= 29)) ? 0 : 1)
    }

    /// Bugünün millî günü (yoksa nil)
    static func bugun(_ simdi: Date = .now) -> MilliGun? {
        let p = istanbul.dateComponents([.month, .day], from: simdi)
        return gunler.first { $0.ay == p.month && $0.gun == p.day }
    }

    /// Bugünden sonraki ilk millî gün ve kalan gün
    static func siradaki(_ simdi: Date = .now) -> (MilliGun, Int) {
        gunler.map { ($0, gunFarki(simdi, $0.ay, $0.gun)) }.filter { $0.1 > 0 }.min { $0.1 < $1.1 }!
    }

    /// 10 Kasım 09:05–09:06 (Türkiye saati): saygı duruşu dakikası.
    static func saygiDurusu(_ simdi: Date = .now) -> Bool {
        let p = istanbul.dateComponents([.month, .day, .hour, .minute], from: simdi)
        return p.month == 11 && p.day == 10 && p.hour == 9 && p.minute == 5
    }

    /// Türkiye saatiyle bir sonraki gece yarısı
    static func yarin(_ simdi: Date = .now) -> Date {
        let c = istanbul
        return c.date(byAdding: .day, value: 1, to: c.startOfDay(for: simdi))!
    }

    /// Bu yılın (ya da gelecek yılın) 10 Kasım 09:05'i
    static func saygiAni(_ simdi: Date = .now) -> Date {
        let c = istanbul
        let y = c.component(.year, from: simdi)
        let bu = c.date(from: DateComponents(year: y, month: 11, day: 10, hour: 9, minute: 5))!
        return bu.addingTimeInterval(60) > simdi ? bu : c.date(from: DateComponents(year: y + 1, month: 11, day: 10, hour: 9, minute: 5))!
    }
}
