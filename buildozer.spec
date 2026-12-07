[app]

title = Ad Spike
package.name = adspike
package.domain = com.example.adspike
version = 0.1.0

source.dir = .
source.filename = main.py

requirements = python3,kivy,pyjnius

# ПИН: стабильный релиз p4a вместо подвижного master.
# Опция обязана жить в секции [app]: buildozer читает её через
# config.get('app', 'p4a.branch', fallback='master') — в [buildozer]
# она молча игнорируется (проверено по исходнику targets/android.py).
p4a.branch = v2026.05.09

android.api = 35
android.minapi = 24
android.archs = arm64-v8a
android.permissions = INTERNET,AD_ID

android.gradle_repositories = "maven { url 'https://ads.maven.yandex.net/' }"
android.add_gradle_repositories = "maven { url 'https://ads.maven.yandex.net/' }"
android.gradle_dependencies = com.yandex.android:mobileads:8.6.0

android.accept_sdk_license = True
android.build_tools_version = 34.0.0

orientation = portrait
fullscreen = 0

source.include_exts = py,png,jpg,kv,atlas
source.exclude_dirs = tests,.git,__pycache__,bin,.buildozer
source.exclude_patterns = *.md,*.spec,*.yml,Makefile

[buildozer]
log_level = 2
warn_on_root = 1
