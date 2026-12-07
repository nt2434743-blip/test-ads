"""Мост Kivy -> Yandex Mobile Ads SDK 8.x (rewarded).
Написан по официальной документации SDK 8 (quick-start, rewarded guide,
javadoc): RewardedAdLoader(context) + AdRequest.Builder(adUnitId),
слушатель загрузки передаётся в loadAd(request, listener).

СТАТУС: проверка на устройстве впереди — это и есть цель спайка.
Если Java упадёт на сигнатуре loadAd (расхождение между подверсиями 8.x),
в logcat будет точная ошибка — правится точечно.
"""
from kivy.clock import Clock
from jnius import autoclass, PythonJavaClass, java_method

DEMO_BLOCK_ID = "demo-rewarded-yandex"

# SDK 8: MobileAds удалён, инициализация -> YandexAds. Пробуем оба имени,
# чтобы мост переживал и 7.x, и 8.x.
try:
    _MobileAds = autoclass("com.yandex.mobile.ads.common.YandexAds")
except Exception:
    _MobileAds = autoclass("com.yandex.mobile.ads.common.MobileAds")

_AdRequestBuilder = autoclass("com.yandex.mobile.ads.common.AdRequest$Builder")
_RewardedAdLoader = autoclass("com.yandex.mobile.ads.rewarded.RewardedAdLoader")
_Activity = autoclass("org.kivy.android.PythonActivity")


class _LoadListener(PythonJavaClass):
    """Слушатель загрузки. В SDK 8 передаётся прямо в loadAd(request, listener);
    запасной путь — setAdLoadListener (пробуем оба, см. YandexRewardedAd.preload)."""
    __javainterfaces__ = ["com/yandex/mobile/ads/rewarded/RewardedAdLoadListener"]
    __javacontext__ = "app"

    def __init__(self, bridge):
        super().__init__()
        self.bridge = bridge

    @java_method("(Lcom/yandex/mobile/ads/rewarded/RewardedAd;)V")
    def onAdLoaded(self, ad):
        self.bridge._to_main(self.bridge._show_loaded, ad)

    @java_method("(Lcom/yandex/mobile/ads/common/AdRequestError;)V")
    def onAdFailedToLoad(self, error):
        self.bridge._to_main(self.bridge._fail, str(error))


class _EventListener(PythonJavaClass):
    """Слушатель показа. Полный набор методов SDK 8:
    onAdShown, onAdFailedToShow, onAdDismissed, onAdClicked,
    onAdImpression, onRewarded. Метода onReturnedToApplication больше нет.
    Не реализованные здесь методы интерфейса Java вызывает на прокси безопасно,
    pyjnius игнорирует незарегистрированные."""
    __javainterfaces__ = ["com/yandex/mobile/ads/rewarded/RewardedAdEventListener"]
    __javacontext__ = "app"

    def __init__(self, bridge):
        super().__init__()
        self.bridge = bridge

    @java_method("(Lcom/yandex/mobile/ads/rewarded/RewardedAd;)V")
    def onAdShown(self, ad):
        pass

    @java_method("(Lcom/yandex/mobile/ads/common/AdError;)V")
    def onAdFailedToShow(self, error):
        self.bridge._to_main(self.bridge._fail, "show failed: " + str(error))

    @java_method("()V")
    def onAdDismissed(self):
        self.bridge._to_main(self.bridge._finish, None)

    @java_method("()V")
    def onAdClicked(self):
        pass

    @java_method("(Lcom/yandex/mobile/ads/common/ImpressionData;)V")
    def onAdImpression(self, data):
        pass

    @java_method("(Lcom/yandex/mobile/ads/rewarded/Reward;)V")
    def onRewarded(self, reward):
        self.bridge.rewarded = True


class YandexRewardedAd:
    """Правила из документации:
    - показ только по действию пользователя (pending-флаг);
    - один инстанс загрузчика на все загрузки;
    - после закрытия снять слушатель (setAdEventListener(null)) и отпустить ссылку;
    - не перезапускать загрузку из onAdFailedToLoad — повторную попытку
      делает следующий вызов preload().
    """

    def __init__(self, on_reward, on_error):
        self.on_reward = on_reward
        self.on_error = on_error
        self.rewarded = False
        self.pending_show = False
        self.ad = None
        self._listener_refs = []  # удерживаем прокси, иначе Java их потеряет

        self.activity = _Activity.mCurrentActivity or _Activity.mActivity

        # Явная инициализация — подстраховка; по умолчанию SDK 8
        # инициализируется автоматически.
        try:
            _MobileAds.initialize(self.activity)
        except Exception:
            pass

        # SDK 8: adUnitId НЕ в конструкторе загрузчика
        self.loader = _RewardedAdLoader(self.activity)
        self.load_listener = _LoadListener(self)
        self.event_listener = _EventListener(self)
        self._listener_refs = [self.load_listener, self.event_listener]

        # Оба пути регистрации слушателя загрузки: сначала SDK 8 (в loadAd),
        # при отсутствии такого перегруженного метода — старый setAdLoadListener.
        try:
            self.loader.setAdLoadListener(self.load_listener)
        except Exception:
            pass

    def preload(self):
        request = _AdRequestBuilder(DEMO_BLOCK_ID).build()
        loaded = False
        # Путь SDK 8: loadAd(request, listener)
        try:
            self.loader.loadAd(request, self.load_listener)
            loaded = True
        except Exception:
            pass
        if not loaded:
            # Запасной путь: слушатель уже зарегистрирован через setAdLoadListener
            self.loader.loadAd(request)

    def show(self):
        self.rewarded = False
        self.pending_show = True
        if self.ad is not None:
            self._show_now()

    # --- переходы из Java-потоков в главный поток Kivy ---
    def _to_main(self, fn, arg):
        Clock.schedule_once(lambda dt: fn(arg), 0)

    def _show_loaded(self, ad):
        self.ad = ad
        try:
            ad.setAdEventListener(self.event_listener)
        except Exception:
            pass
        if self.pending_show:
            self._show_now()
        # Иначе ролик прогрет и ждёт нажатия кнопки.

    def _show_now(self):
        self.pending_show = False
        try:
            self.ad.show(self.activity)
        except Exception as e:
            self._to_main(self._fail, "show exception: " + str(e))

    def _finish(self, _):
        if self.rewarded:
            self.on_reward()
        else:
            self.on_error("ролик закрыт без награды")
        if self.ad is not None:
            try:
                self.ad.setAdEventListener(None)
            except Exception:
                pass
        self.ad = None
        # Перепрогрев к следующему просмотру
        Clock.schedule_once(lambda dt: self.preload(), 0)

    def _fail(self, message):
        self.pending_show = False
        self.on_error(message)
