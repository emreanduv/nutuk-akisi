// Nutuk Salonu — Apple Watch uygulaması. Bir Mr. Anduv! yapımıdır.
import SwiftUI

@main
struct NutukSaatApp: App {
    var body: some Scene {
        WindowGroup { KokGorunum() }
    }
}

/// İlk ekran her açılışta dil sorusudur; önceki seçim işaretli gelir.
struct KokGorunum: View {
    @AppStorage("dil") private var kayitliDil: String = ""
    @State private var secildi = false
    var body: some View {
        if secildi, let d = Dil(rawValue: kayitliDil) {
            AnaEkran(dil: d)
        } else {
            List {
                Section {
                    ForEach(Dil.allCases) { d in
                        Button { kayitliDil = d.rawValue; secildi = true } label: {
                            HStack {
                                Text(d.ad).foregroundStyle(Renk.panel)
                                Spacer()
                                if d.rawValue == kayitliDil { Image(systemName: "checkmark").foregroundStyle(Renk.sari) }
                            }
                        }
                    }
                } header: { Text("Dil / Language") }
            }
        }
    }
}

struct AnaEkran: View {
    let dil: Dil
    private var tr: Bool { dil == .tr }

    var body: some View {
        TimelineView(.periodic(from: .now, by: 1)) { ctx in
            if MilliTakvim.saygiDurusu(ctx.date) {
                saygi
            } else {
                icerik(ctx.date)
            }
        }
    }

    /// 10 Kasım 09:05: bir dakika her şey durur; yalnız gri ay-yıldız ve saat.
    private var saygi: some View {
        VStack(spacing: 8) {
            HilalYildiz(renk: Renk.soluk, yildizRengi: Renk.soluk).frame(width: 64, height: 46)
            Text("09:05").font(.system(size: 30, weight: .bold).monospacedDigit()).foregroundStyle(Renk.soluk)
            Text(tr ? "Saygı duruşu" : "A minute of silence").font(.system(size: 13)).foregroundStyle(Renk.soluk)
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .background(Color.black)
    }

    private func icerik(_ an: Date) -> some View {
        let kalan = MilliTakvim.bayramaKalanGun(an)
        let bugun = MilliTakvim.bugun(an)
        let (sira, siraGun) = MilliTakvim.siradaki(an)
        return ScrollView {
            VStack(spacing: 6) {
                HStack {
                    // Text(_:format:) cihazın dilini kullanır; seçilen dil için metin olarak biçimlenir.
                    Text(an.formatted(Date.FormatStyle(locale: Locale(identifier: tr ? "tr_TR" : "en_GB")).day().month(.wide)))
                        .foregroundStyle(Renk.soluk)
                    Spacer()
                    Text("1923").foregroundStyle(Renk.altin)
                }
                .font(.system(size: 12, weight: .semibold))

                // 29 Ekim paneli
                VStack(spacing: 0) {
                    Text(kalan == 0 ? (tr ? "CUMHURİYET BAYRAMI" : "REPUBLIC DAY") : (tr ? "29 EKİM'E" : "TO 29 OCTOBER"))
                        .font(.system(size: 11, weight: .bold)).foregroundStyle(.white)
                        .frame(maxWidth: .infinity).padding(.vertical, 3).background(kalan == 0 ? Renk.al : Renk.yesil)
                    if kalan == 0 {
                        HilalYildiz().frame(width: 70, height: 50).padding(.vertical, 6)
                    } else {
                        Text("\(kalan)")
                            .font(.system(size: 40, weight: .bold).monospacedDigit()).foregroundStyle(Renk.murekkep).padding(.top, 2)
                        Text(tr ? "gün kaldı" : "days to go").font(.system(size: 12)).foregroundStyle(Renk.murekkep2)
                    }
                    Text(tr ? "Cumhuriyet \(MilliTakvim.cumhuriyetYasi(an)) yaşında" : "The Republic is \(MilliTakvim.cumhuriyetYasi(an))")
                        .font(.system(size: 12, weight: .semibold)).foregroundStyle(Renk.murekkep).padding(.vertical, 5)
                }
                .background(Renk.panel).clipShape(RoundedRectangle(cornerRadius: 8))

                // Bugün (bayramda kırmızı, anmada gri ay-yıldız)
                if let g = bugun, g.ay != 10 || g.gun != 29 {
                    HStack(spacing: 8) {
                        HilalYildiz(renk: g.tur == .bayram ? Renk.al : Renk.soluk, yildizRengi: g.tur == .bayram ? .white : Renk.soluk)
                            .frame(width: 26, height: 19)
                        Text(g.ad(dil)).font(.system(size: 13, weight: .bold))
                            .foregroundStyle(g.tur == .bayram ? Renk.sari : Renk.soluk)
                            .multilineTextAlignment(.leading)
                        Spacer(minLength: 0)
                    }
                    .padding(8).background(Renk.kutu).clipShape(RoundedRectangle(cornerRadius: 8))
                }

                // Sıradaki millî gün
                HStack {
                    VStack(alignment: .leading, spacing: 1) {
                        Text(tr ? "SIRADAKİ" : "NEXT").font(.system(size: 10, weight: .bold)).foregroundStyle(Renk.soluk)
                        Text(sira.ad(dil)).font(.system(size: 13, weight: .semibold)).foregroundStyle(Renk.panel)
                            .lineLimit(2).minimumScaleFactor(0.7)
                    }
                    Spacer(minLength: 4)
                    Text(tr ? "\(siraGun) gün" : "\(siraGun) d").font(.system(size: 15, weight: .bold).monospacedDigit())
                        .foregroundStyle(Renk.sari).fixedSize()
                }
                .padding(8).background(Renk.kutu).clipShape(RoundedRectangle(cornerRadius: 8))

                Text("Bir Mr. Anduv! yapımıdır.").font(.system(size: 11)).foregroundStyle(Renk.altin).padding(.top, 2)
            }
        }
        .background(Renk.zemin)
    }
}
