# Ad Spike

Спайк рекламной интеграции: Yandex Mobile Ads SDK внутри Kivy-приложения
через pyjnius-мост.

## Файлы

- main.py — логика: кнопка -> ролик -> «Награда получена», лимит 3 в день
- ads.py — провайдер: FakeAd на десктопе, YandexRewardedAd на Android
- android_ad.py — мост pyjnius (черновик, не проверен на устройстве)
- buildozer.spec — конфиг сборки APK

## Локально

    pip install kivy
    python main.py

## Сборка APK

Push в main -> GitHub Actions соберёт -> скачать APK из артефактов
прогона.

## Критерии успеха спайка

- [ ] Пустое Kivy-приложение собирается и запускается на телефоне
- [ ] Демо-ролик РСЯ (demo-rewarded-yandex) показывается по нажатию кнопки
- [ ] Колбэк награды доходит до Python (надпись «Награда получена»)
- [ ] Анализатор SDK в logcat: Ad type rewarded was integrated successfully
