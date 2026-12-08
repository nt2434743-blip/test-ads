"""Мост Kivy → Yandex Mobile Ads SDK (rewarded) + самодиагностика dex."""
import traceback
import zipfile

from kivy.clock import Clock
from jnius import autoclass, PythonJavaClass, java_method

DEMO_BLOCK_ID = "demo-rewarded-yandex"
MARKER = b"com/yandex/mobile/ads/common/MobileAds"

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
                    _diag.append(f"SDK НАЙДЕН в {name}, всего dex: {len(dexes)}")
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


_MobileAds = _load_class("com.yandex.mobile.ads.common.MobileAds")
_AdRequestBuilder = _load_class("com.yandex.mobile.ads.common.AdRequest$Builder")
_RewardedAdLoader = _load_class("com.yandex.mobile.ads.rewarded.RewardedAdLoader")
_Activity = _load_class("org.kivy.android.PythonActivity")

if _MobileAds is None or _AdRequestBuilder is None or _RewardedAdLoader is None:
    _scan_apk_for_sdk()


def sdk_diagnostics():
    return "; ".join(_diag) or "диагностика не запускалась"


# ... дальше твой текущий файл без изменений: _Listener, YandexRewardedAd
