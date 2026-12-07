[app]

title = Ad Spike
package.name = adspike
package.domain = com.example.adspike
version = 0.1.0

source.dir = .
source.filename = main.py

requirements = python3,kivy==2.3.0,pyjnius

# SDK 8 требует compileSdkVersion 35+
android.api = 35
android.minapi = 24
android.archs = arm64-v8a
android.permissions = INTERNET,AD_ID

# SDK Яндекса: новые версии НЕ публикуются в Maven Central,
# поэтому нужен репозиторий Яндекса. Вариант A:
android.gradle_repositories = maven { url "https://ads.maven.yandex.net/maven2/" }
# Если gradle не найдёт артефакт, попробуй вариант B (поддерживается
# шаблоном p4a): android.add_gradle_repositories = ...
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
