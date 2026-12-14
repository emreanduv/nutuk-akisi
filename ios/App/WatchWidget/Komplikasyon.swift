// Nutuk Salonu — saat kadranı parçası: 29 Ekim'e kalan gün, bugünün millî günü, 10 Kasım saygı duruşu.
import SwiftUI
import WidgetKit

struct MilliKayit: TimelineEntry {
    let date: Date
    let kalan: Int
    let yas: Int
    let bugun: MilliGun?
    let saygi: Bool
}

struct MilliSaglayici: TimelineProvider {
    private func kayit(_ an: Date) -> MilliKayit {
        MilliKayit(date: an, kalan: MilliTakvim.bayramaKalanGun(an), yas: MilliTakvim.cumhuriyetYasi(an),
                   bugun: MilliTakvim.bugun(an), saygi: MilliTakvim.saygiDurusu(an))
    }
    func placeholder(in context: Context) -> MilliKayit { kayit(.now) }
    func getSnapshot(in context: Context, completion: @escaping (MilliKayit) -> Void) { completion(kayit(.now)) }
    func getTimeline(in context: Context, completion: @escaping (Timeline<MilliKayit>) -> Void) {
        // Önümüzdeki üç gece yarısı + (yakınsa) 10 Kasım 09:05 ve 09:06
        var anlar: [Date] = [.now]
        var g = Date.now
        for _ in 0..<3 { g = MilliTakvim.yarin(g); anlar.append(g) }
        let s = MilliTakvim.saygiAni()
        if s < anlar.last! { anlar += [s, s.addingTimeInterval(60)] }
        anlar.sort()
        completion(Timeline(entries: anlar.map(kayit), policy: .after(anlar.last!)))
    }
}

struct MilliGorunum: View {
    @Environment(\.widgetFamily) private var aile
    let k: MilliKayit
    private let dil = Dil.cihaz
    private var tr: Bool { dil == .tr }
    private var etiket: String { tr ? "29 Ekim'e" : "To 29 Oct" }
    private var ayYildizRengi: Color { k.saygi || k.bugun?.tur == .anma ? .gray : Renk.al }

    var body: some View {
        switch aile {
        case .accessoryInline:
            if k.saygi { Text(tr ? "09:05 · Saygı duruşu" : "09:05 · Silence") }
            else if let g = k.bugun { Text(g.ad(dil)) }
            else { Text(tr ? "29 Ekim'e \(k.kalan) gün" : "\(k.kalan) days to 29 Oct") }
        case .accessoryCircular:
            VStack(spacing: 0) {
                HilalYildiz(renk: ayYildizRengi, yildizRengi: k.saygi || k.bugun?.tur == .anma ? .gray : .white)
                    .frame(width: 24, height: 17)
                Text(k.kalan == 0 ? "\(k.yas)" : "\(k.kalan)").font(.system(size: 17, weight: .bold)).monospacedDigit()
                    .lineLimit(1).minimumScaleFactor(0.6)
            }
            .widgetAccentable()
        #if os(watchOS)
        case .accessoryCorner:
            Text("\(k.kalan)").font(.system(size: 16, weight: .bold)).monospacedDigit()
                .widgetLabel { Text(k.bugun?.ad(dil) ?? etiket) }
        #endif
        default:
            HStack(spacing: 8) {
                HilalYildiz(renk: ayYildizRengi, yildizRengi: k.saygi || k.bugun?.tur == .anma ? .gray : .white)
                    .frame(width: 30, height: 22)
                VStack(alignment: .leading, spacing: 1) {
                    if k.saygi {
                        Text(tr ? "Saygı duruşu" : "A minute of silence").font(.system(size: 15, weight: .bold))
                        Text("09:05").font(.system(size: 13)).monospacedDigit()
                    } else {
                        Text(k.kalan == 0 ? (tr ? "Cumhuriyet Bayramı" : "Republic Day") : (tr ? "29 Ekim'e \(k.kalan) gün" : "\(k.kalan) days to 29 Oct"))
                            .font(.system(size: 15, weight: .bold)).lineLimit(1).minimumScaleFactor(0.6)
                        Text(k.bugun.map { $0.ad(dil) } ?? (tr ? "Cumhuriyet \(k.yas) yaşında" : "The Republic is \(k.yas)"))
                            .font(.system(size: 12)).foregroundStyle(.secondary).lineLimit(2).minimumScaleFactor(0.7)
                    }
                }
                Spacer(minLength: 0)
            }
        }
    }
}

@main
struct NutukSalonuKomplikasyon: Widget {
    var body: some WidgetConfiguration {
        StaticConfiguration(kind: "NutukSalonu1923", provider: MilliSaglayici()) { k in
            MilliGorunum(k: k).containerBackground(for: .widget) { Color.clear }
        }
        .configurationDisplayName("29 Ekim")
        .description("29 Ekim'e kalan gün ve millî günler")
        .supportedFamilies([.accessoryRectangular, .accessoryCircular, .accessoryCorner, .accessoryInline])
    }
}
