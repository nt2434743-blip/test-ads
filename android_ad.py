"""Мост Kivy → Yandex Mobile Ads SDK (rewarded)."""
import traceback

from kivy.clock import Clock
from jnius import autoclass, PythonJavaClass, java_method

DEMO_BLOCK_ID = "demo-rewarded-yandex"


class MissingSdkError(Exception):
    """Классы рекламного SDK не найдены в APK."""


def _load_class(name):
    """Грузит Java-класс. Если autoclass не находит — пробует загрузчик
    приложения напрямую и печатает в лог, что видит. Ничего не бросает."""
    try:
        return autoclass(name)
    except Exception:
        print(f"[android_ad] autoclass не нашёл {name}:")
        print(traceback.format_exc())
    try:
        act = autoclass("org.kivy.android.PythonActivity")
        cls = act.mActivity.getClassLoader().loadClass(name)
        print(f"[android_ad] через loadClass нашёл: {cls}")
        return cls
    except Exception:
        print(f"[android_ad] класса {name} нет в APK:")
        print(traceback.format_exc())
        return None


_MobileAds = _load_class("com.yandex.mobile.ads.common.MobileAds")
_AdRequestBuilder = _load_class("com.yandex.mobile.ads.common.AdRequest$Builder")
_RewardedAdLoader = _load_class("com.yandex.mobile.ads.rewarded.RewardedAdLoader")
_Activity = _load_class("org.kivy.android.PythonActivity")


class _Listener(PythonJavaClass):
    __javainterfaces__ = ["com/yandex/mobile/ads/rewarded/RewardedAdEventListener"]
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

    @java_method("(Lcom/yandex/mobile/ads/rewarded/Reward;)V")
    def onRewarded(self, reward):
        self.bridge.rewarded = True

    @java_method("()V")
    def onAdDismissed(self):
        self.bridge._to_main(self.bridge._finish, None)

    @java_method("()V")
    def onAdShown(self):
        pass

    @java_method("()V")
    def onAdClicked(self):
        pass

    @java_method("()V")
    def onReturnedToApplication(self):
        pass


class YandexRewardedAd:
    def __init__(self, on_reward, on_error):
        if _MobileAds is None or _RewardedAdLoader is None or _AdRequestBuilder is None:
            raise MissingSdkError(
                "классы Yandex SDK не найдены в APK — подробности в логкате, тег [android_ad]"
            )

        self.on_reward = on_reward
        self.on_error = on_error
        self.rewarded = False
        self.ad = None

        self.activity = _Activity.mActivity
        _MobileAds.initialize(self.activity)

        self.loader = _RewardedAdLoader(self.activity, DEMO_BLOCK_ID)
        self.listener = _Listener(self)
        self.loader.setAdLoadListener(self.listener)

    def preload(self):
        self.loader.loadAd(_AdRequestBuilder().build())

    def show(self):
        self.rewarded = False
        if self.ad is None:
            self.loader.loadAd(_AdRequestBuilder().build())

    # --- всё из Java-потоков пересылаем в главный поток Kivy ---
    def _to_main(self, fn, arg):
        Clock.schedule_once(lambda dt: fn(arg), 0)

    def _show_loaded(self, ad):
        self.ad = ad
        ad.setAdEventListener(self.listener)
        ad.show(self.activity)

    def _finish(self, _):
        if self.rewarded:
            self.on_reward()
        else:
            self.on_error("ролик закрыт без награды")
        self.ad = None
        self.preload()

    def _fail(self, message):
        self.on_error(message)
