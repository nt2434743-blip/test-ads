"""Мост Kivy → Yandex Mobile Ads SDK 8 (rewarded) + самодиагностика dex."""
import traceback
import zipfile

from kivy.clock import Clock
from jnius import autoclass, PythonJavaClass, java_method

DEMO_BLOCK_ID = "demo-rewarded-yandex"
MARKER = b"com/yandex/mobile/ads/rewarded/RewardedAdLoader"

_diag = []


def _scan_apk_for_sdk():
    """Открывает свой APK и ищет класс SDK в dex-файлах."""
    try:
        act = autoclass("org.kivy.android.PythonActivity")
        apk = act.mActivity.getApplicationInfo().sourceDir
        with zipfile.ZipFile(apk) as z:
            dexes = [n for n in z.namelist() if n.endswith(".dex")]
            for name in dexes:
                if MARKER in z.read(name):
                    _diag.append(f"SDK НАЙДЕН в {name} (всего dex: {len(dexes)})")
                    return
            _diag.append(f"SDK НЕТ ни в одном dex (всего dex: {len(dexes)})")
    except Exception as e:
        _diag.append(f"скан не удался: {type(e).__name__}: {e}")


def _load_class(name):
    try:
        return autoclass(name)
    except Exception:
        print("[android_ad] autoclass не нашёл", name)
        print(traceback.format_exc())
    try:
        act = autoclass("org.kivy.android.PythonActivity")
        cls = act.mActivity.getClassLoader().loadClass(name)
        print("[android_ad] loadClass нашёл:", cls)
        return cls
    except Exception:
        print("[android_ad] loadClass тоже не нашёл", name)
        return None


def sdk_diagnostics():
    return "; ".join(_diag) or "классы SDK загрузились нормально"


def _invoke_load_ad(loader, request, listener):
    """Вызывает loadAd(AdRequest, RewardedAdLoadListener) через отражение.

    Прямой вызов через pyjnius опасен: в SDK 8 (Kotlin) у RewardedAdLoader
    два перегруза loadAd — публичный с листенером и suspend-версия с
    Continuation. pyjnius выбирает suspend-версию, JNI отбрасывает аргумент
    с ошибкой 'bad arguments', и Android убивает процесс (SIGABRT).
    Отражение вызывает строго нужный перегруз по типам параметров.
    """
    methods = loader.getClass().getMethods()
    for i in range(len(methods)):
        m = methods[i]
        if m.getName() != "loadAd":
            continue
        params = m.getParameterTypes()
        if (len(params) == 2
                and params[0].getName().endswith("common.AdRequest")
                and params[1].getName().endswith("RewardedAdLoadListener")):
            m.invoke(loader, request, listener)
            return
    raise RuntimeError("метод loadAd(AdRequest, RewardedAdLoadListener) не найден")


_Activity = autoclass("org.kivy.android.PythonActivity")
_AdRequest = _load_class("com.yandex.mobile.ads.common.AdRequest")
_RewardedAdLoader = _load_class("com.yandex.mobile.ads.rewarded.RewardedAdLoader")
_RewardedAd = _load_class("com.yandex.mobile.ads.rewarded.RewardedAd")
_AdRequestBuilder = _load_class("com.yandex.mobile.ads.common.AdRequest$Builder")

_required = {
    "AdRequest": _AdRequest,
    "RewardedAdLoader": _RewardedAdLoader,
    "RewardedAd": _RewardedAd,
}
_missing = [k for k, v in _required.items() if v is None]
if _missing:
    _scan_apk_for_sdk()
    raise ImportError(
        "нет классов: " + ", ".join(_missing) + ". Проверка: " + sdk_diagnostics()
    )

# SDK 8 инициализируется сам перед первым запросом; ручной вызов — мягкая попытка.
try:
    _MobileAds = _load_class("com.yandex.mobile.ads.common.MobileAds")
    if _MobileAds is not None:
        for method in ("setUserConsented", "setUserConsent"):
            try:
                getattr(_MobileAds, method)(True)
                break
            except Exception:
                pass
        try:
            _MobileAds.initialize(_Activity.mActivity)
        except Exception:
            pass
except Exception as e:
    print("[android_ad] ручная инициализация пропущена:", e)


class _LoadListener(PythonJavaClass):
    """Слушатель загрузки: SDK 8 — методы принимают конкретные классы."""

    __javainterfaces__ = ["com/yandex/mobile/ads/rewarded/RewardedAdLoadListener"]
    __javacontext__ = "app"

    def __init__(self, on_loaded, on_failed):
        super().__init__()
        self._on_loaded = on_loaded
        self._on_failed = on_failed

    @java_method("(Lcom/yandex/mobile/ads/rewarded/RewardedAd;)V")
    def onAdLoaded(self, ad):
        Clock.schedule_once(lambda dt: self._on_loaded(ad), 0)

    @java_method("(Lcom/yandex/mobile/ads/common/AdRequestError;)V")
    def onAdFailedToLoad(self, error):
        desc = ""
        try:
            desc = error.getDescription()
        except Exception:
            desc = str(error)
        Clock.schedule_once(lambda dt: self._on_failed(desc), 0)


class _EventListener(PythonJavaClass):
    """Слушатель жизненного цикла показа. Награда приходит в onRewarded."""

    __javainterfaces__ = ["com/yandex/mobile/ads/rewarded/RewardedAdEventListener"]
    __javacontext__ = "app"

    def __init__(self, owner):
        super().__init__()
        self._owner = owner

    @java_method("()V")
    def onAdShown(self):
        print("[android_ad] показ начался")

    @java_method("(Lcom/yandex/mobile/ads/common/AdError;)V")
    def onAdFailedToShow(self, error):
        desc = ""
        try:
            desc = error.getDescription()
        except Exception:
            desc = str(error)
        Clock.schedule_once(lambda dt: self._owner._failed_show(desc), 0)

    @java_method("()V")
    def onAdDismissed(self):
        Clock.schedule_once(lambda dt: self._owner._dismissed(), 0)

    @java_method("()V")
    def onAdClicked(self):
        pass

    @java_method("(Lcom/yandex/mobile/ads/common/ImpressionData;)V")
    def onAdImpression(self, data):
        pass

    @java_method("(Lcom/yandex/mobile/ads/rewarded/Reward;)V")
    def onRewarded(self, reward):
        Clock.schedule_once(lambda dt: self._owner._rewarded(), 0)


class YandexRewardedAd:
    """Rewarded-реклама Yandex SDK 8 с колбэками в Kivy."""

    def __init__(self, on_reward, on_error):
        self._on_reward = on_reward
        self._on_error = on_error
        self._ad = None
        self._ready = False
        self._loading = False
        self._load_listener = None
        self._event_listener = None
        self._loader = None
        Clock.schedule_once(lambda dt: self.preload(), 2.0)

    def preload(self):
        if self._ready or self._loading:
            return
        try:
            request = _AdRequestBuilder(DEMO_BLOCK_ID).build()
            self._load_listener = _LoadListener(self._loaded, self._load_failed)
            self._loader = _RewardedAdLoader(_Activity.mActivity)
            _invoke_load_ad(self._loader, request, self._load_listener)
            self._loading = True
        except Exception as e:
            print("[android_ad] loadAd не удался:")
            print(traceback.format_exc())
            self._on_error(f"загрузка: {type(e).__name__}: {e}")

    def _loaded(self, ad):
        self._loading = False
        try:
            self._event_listener = _EventListener(self)
            ad.setAdEventListener(self._event_listener)
            self._ad = ad
            self._ready = True
        except Exception as e:
            self._on_error(f"подготовка: {type(e).__name__}: {e}")

    def _load_failed(self, desc):
        self._loading = False
        self._on_error(f"SDK не выдал рекламу: {desc}")

    def _rewarded(self):
        self._on_reward()

    def _dismissed(self):
        self._ad = None
        self._ready = False
        Clock.schedule_once(lambda dt: self.preload(), 0.5)

    def _failed_show(self, desc):
        self._ad = None
        self._ready = False
        Clock.schedule_once(lambda dt: self.preload(), 0.5)
        self._on_error(f"показ не удался: {desc}")

    def show(self):
        if self._ready and self._ad is not None:
            try:
                self._ad.show(_Activity.mActivity)
            except Exception as e:
                self._on_error(f"показ: {type(e).__name__}: {e}")
        else:
            self._on_error("реклама ещё не готова, загрузка идёт")
