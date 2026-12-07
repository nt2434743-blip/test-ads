[app]

title = Ad Spike
package.name = adspike
package.domain = com.example.adspike
version = 0.1.0

# ГДЕ ЛЕЖИТ КОД: точка = корень репозитория (там же, где spec)
source.dir = .
source.filename = main.py

requirements = python3,kivy==2.3.0,pyjnius

android.api = 34
android.minapi = 24
android.archs = arm64-v8a
android.permissions = INTERNET,AD_ID

# Зависимость Яндекса добавим ПОСЛЕ первой успешной сборки:
# android.gradle_dependencies = com.yandex.android:mobileads:7.16.0

orientation = portrait
fullscreen = 0

log_level = 2
warn_on_root = 1

source.include_exts = py,png,jpg,kv,atlas
source.exclude_dirs = tests,.git,__pycache__,bin,.buildozer
source.exclude_patterns = *.md,*.spec,*.yml,Makefile
