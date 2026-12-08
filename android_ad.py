"""Мост Kivy → Yandex Mobile Ads SDK 8 (rewarded).

Боевой путь — Java-мост org.adspike.AdBridge, вкомпилированный в APK
(шаг Clone p4a в build.yml копирует его в исходники bootstrap).
Слушатели и выбор перегрузки loadAd разрешает Java-компилятор,
Python только вызывает статические методы моста и опрашивает состояние.
"""
import traceback
import zipfile

from kivy.clock import Clock
from jnius import autoclass

DEMO_BLOCK_ID = "demo-rewarded-yandex"
MARKER = b"com/yandex/mobile/ads/rewarded/RewardedAdLoader"

_diag = []


def _scan_apk_for_sdk():
    """Открывает свой APK и ищет классы SDK в dex (для диагностики)."""
    try:
        act = autoclass("org.kivy.android.PythonActivity")
        apk = act.mActivity.getApplicationInfo().sourceDir
        with zipfile.ZipFile(apk) as z:
            dexes = [n for n in z.namelist() if n.endswith(".dex")]
            for name in dexes:
                if MARKER in z.read(name):
                    _diag.append("SDK НАЙДЕН в " + name)
                    return
            _diag.append("SDK НЕТ ни в одном dex (всего dex: %d)" % len(dexes))
    except Exception as e:
        _diag.append("скан не удался: %s: %s" % (type(e).__name__, e))


def sdk_diagnostics():
    return "; ".join(_diag) or "классы SDK в dex не проверялись"


_Activity = autoclass("org.kivy.android.PythonActivity")

try:
    _BRIDGE = autoclass("org.adspike.AdBridge")
    print("[android_ad] Java-мост AdBridge найден — основной путь")
except Exception:
    _BRIDGE = None
    print("[android_ad] AdBridge не найден в APK!")
    print(traceback.format_exc())


class YandexRewardedAd:
    """Rewarded-реклама Yandex SDK 8 с колбэками в Kivy.

    Python опрашивает состояние моста раз в 0.5 с и маппит его на
    on_reward / on_error. Прямых вызовов SDK из pyjnius больше нет —
    нет и ошибок перегрузок, прокси и classloader'а.
    """

    def __init__(self, on_reward, on_error):
        self._on_reward = on_reward
        self._on_error = on_error
        self._reward_fired = False
        self._prev_state = "idle"
        if _BRIDGE is not None:
            Clock.schedule_interval(self._poll_bridge, 0.5)
        else:
            _scan_apk_for_sdk()
        Clock.schedule_once(lambda dt: self.preload(), 2.0)

    # ---------- путь через Java-мост ----------

    def preload(self):
        if _BRIDGE is None:
            self._on_error(
                "мост AdBridge не вкомпилирован в APK. Проверка: "
                + sdk_diagnostics()
            )
            return
        self._reward_fired = False
        try:
            state = _BRIDGE.getState()
            if state in ("idle", "loading", "ready", "showing"):
                return
            _BRIDGE.load(_Activity.mActivity, DEMO_BLOCK_ID)
            self._prev_state = "loading"
        except Exception as e:
            print("[android_ad] загрузка через мост не удалась:")
            print(traceback.format_exc())
            self._on_error("загрузка: %s: %s" % (type(e).__name__, e))

    def _poll_bridge(self, dt):
        try:
            state = _BRIDGE.getState()
        except Exception:
            return
        if state == self._prev_state:
            return
        self._prev_state = state
        if state in ("ready", "showing"):
            pass
        elif state == "rewarded":
            if not self._reward_fired:
                self._reward_fired = True
                self._on_reward()
            Clock.schedule_once(lambda dt: self.preload(), 1.0)
        elif state == "dismissed":
            Clock.schedule_once(lambda dt: self.preload(), 0.5)
        elif state in ("failed_load", "failed_show"):
            self._on_error("SDK не выдал рекламу: " + str(_BRIDGE.getError()))
            Clock.schedule_once(lambda dt: self.preload(), 3.0)

    def show(self):
        if _BRIDGE is None:
            self._on_error("мост не вкомпилирован в APK")
            return
        try:
            if _BRIDGE.getState() == "ready":
                _BRIDGE.show(_Activity.mActivity)
            else:
                self._on_error("реклама ещё не готова, загрузка идёт")
        except Exception as e:
            self._on_error("показ: %s: %s" % (type(e).__name__, e))
