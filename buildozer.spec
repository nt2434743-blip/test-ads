[app]

title = Ad Spike
package.name = adspike
package.domain = com.example.adspike
version = 0.1.0

source.dir = .
source.filename = main.py

# Версии kivy/pyjnius задаёт рецепт релиза p4a — не пинаем вручную:
# внутри релиза v2026.05.09 они согласованы между собой и с его Python 3.11
requirements = python3,kivy,pyjnius

# SDK 8 требует compileSdkVersion 35+ и minSdk 21+
android.api = 35
android.minapi = 24
android.archs = arm64-v8a
android.permissions = INTERNET,AD_ID

# SDK Яндекса НЕ публикуется в Maven Central — нужен репозиторий Яндекса.
# Официальный URL: https://ads.maven.yandex.net/ (без /maven2/).
# Имя опции в default.spec задокументировано двусмысленно, поэтому
# пишем ОБА варианта: незнакомое buildozer молча игнорирует.
android.gradle_repositories = "maven { url 'https://ads.maven.yandex.net/' }"
android.add_gradle_repositories = "maven { url 'https://ads.maven.yandex.net/' }"
android.gradle_dependencies = com.yandex.android:mobileads:8.6.0

android.accept_sdk_license = True
android.build_tools_version = 34.0.0

orientation = portrait
fullscreen = 0

log_level = 2
warn_on_root = 1

source.include_exts = py,png,jpg,kv,atlas
source.exclude_dirs = tests,.git,__pycache__,bin,.buildozer
source.exclude_patterns = *.md,*.spec,*.yml,Makefile

[buildozer]
# ПИН: стабильный релиз p4a (10.05.2026) вместо подвижного master.
# Закрывает баги master-стека: несовместимые теги андроид-колёс,
# Python 3.14 без pyjnius/kivy. Здесь: Python 3.11, pyjnius 1.7.0,
# NDK r28c — всё согласовано внутри релиза.
p4a.branch = v2026.05.09
