# Nutuk Salonu: Apple Watch uygulaması ve kadran parçası hedeflerini Xcode projesine ekler (bir kerelik).
# Kullanım: gem install xcodeproj && ruby araclar/saat_hedefi_ekle.rb
require 'xcodeproj'

yol = File.expand_path('../ios/App/App.xcodeproj', __dir__)
p = Xcodeproj::Project.open(yol)
abort 'Saat hedefi zaten var' if p.targets.any? { |t| t.name == 'NutukSalonuWatch' }
app = p.targets.find { |t| t.name == 'App' }

ortak = {
  'CODE_SIGN_STYLE' => 'Automatic', 'CURRENT_PROJECT_VERSION' => '1', 'MARKETING_VERSION' => '1.0.0',
  'SDKROOT' => 'watchos', 'SKIP_INSTALL' => 'YES', 'SWIFT_VERSION' => '5.0', 'TARGETED_DEVICE_FAMILY' => '4',
  'WATCHOS_DEPLOYMENT_TARGET' => '10.0', 'PRODUCT_NAME' => '$(TARGET_NAME)',
}

# Saat uygulaması
saat = p.new_target(:application, 'NutukSalonuWatch', :watchos, '10.0')
gs = p.main_group.new_group('Watch', 'Watch')
%w[NutukSaatApp.swift MilliTakvim.swift].each { |f| saat.add_file_references([gs.new_file(f)]) }
saat.add_resources([gs.new_file('Assets.xcassets')])
saat.build_configurations.each do |c|
  c.build_settings.merge!(ortak).merge!(
    'ASSETCATALOG_COMPILER_APPICON_NAME' => 'AppIcon', 'GENERATE_INFOPLIST_FILE' => 'YES',
    'INFOPLIST_KEY_CFBundleDisplayName' => 'Nutuk Salonu',
    'INFOPLIST_KEY_WKCompanionAppBundleIdentifier' => 'com.anduv.nutukakisi',
    'INFOPLIST_KEY_WKRunsIndependentlyOfCompanionApp' => 'YES',
    'PRODUCT_BUNDLE_IDENTIFIER' => 'com.anduv.nutukakisi.watchkitapp',
    'LD_RUNPATH_SEARCH_PATHS' => ['$(inherited)', '@executable_path/Frameworks'])
end

# Kadran parçası (WidgetKit)
kom = p.new_target(:app_extension, 'NutukSalonuKomplikasyon', :watchos, '10.0')
gk = p.main_group.new_group('WatchWidget', 'WatchWidget')
kom.add_file_references([gk.new_file('Komplikasyon.swift')])
gk.new_file('Info.plist')
kom.add_file_references([gs.files.find { |f| f.path == 'MilliTakvim.swift' }])
kom.build_configurations.each do |c|
  c.build_settings.merge!(ortak).merge!(
    'APPLICATION_EXTENSION_API_ONLY' => 'YES', 'INFOPLIST_FILE' => 'WatchWidget/Info.plist',
    'PRODUCT_BUNDLE_IDENTIFIER' => 'com.anduv.nutukakisi.watchkitapp.komplikasyon',
    'LD_RUNPATH_SEARCH_PATHS' => ['$(inherited)', '@executable_path/Frameworks', '@executable_path/../../Frameworks'])
end

# Kadran parçası saat uygulamasına, saat uygulaması telefon uygulamasına gömülür
saat.add_dependency(kom)
gom = saat.new_copy_files_build_phase('Embed Foundation Extensions')
gom.symbol_dst_subfolder_spec = :plug_ins
gom.add_file_reference(kom.product_reference, true).settings = { 'ATTRIBUTES' => ['RemoveHeadersOnCopy'] }

app.add_dependency(saat)
gw = app.new_copy_files_build_phase('Embed Watch Content')
gw.dst_subfolder_spec = '16'
gw.dst_path = '$(CONTENTS_FOLDER_PATH)/Watch'
gw.add_file_reference(saat.product_reference, true).settings = { 'ATTRIBUTES' => ['RemoveHeadersOnCopy'] }

# xcodeproj'un eklediği SDK sürümüne bağlı Foundation.framework bağını kaldır (gerekmez, Xcode sürümü değişince kırılır)
[saat, kom].each do |t|
  t.frameworks_build_phase.files.dup.each { |bf| t.frameworks_build_phase.remove_build_file(bf) }
  t.build_configurations.each { |c| c.build_settings.delete('ASSETCATALOG_COMPILER_GLOBAL_ACCENT_COLOR_NAME') }
end
p.files.select { |f| f.path.to_s.include?('WatchOS') && f.path.to_s.end_with?('Foundation.framework') }.each(&:remove_from_project)

p.save
puts 'Saat hedefleri eklendi'
