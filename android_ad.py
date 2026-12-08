"""Мост Kivy → Yandex Mobile Ads SDK 8 (rewarded) через Java-класс AdBridge.

AdBridge вкомпилирован в APK шагом «Clone p4a, patch compileSdk and inject
AdBridge» из build.yml: файл кладётся в исходники bootstrap (src/main/java),
которые Gradle компилирует. Слушатели и выбор перегрузки loadAd разрешает
javac, Python только вызывает статические методы моста и опрашивает состояние.
"""
import traceback
import zipfile

from kivy.clock import Clock
from jnius import autoclass

DEMO_BLOCK_ID = "demo-rewarded-yandex"
MARKER_SDK = b"com/yandex/mobile/ads/rewarded/RewardedAdLoader"
MARKER_BRIDGE = b"org/adspike/AdBridge"

_diag = []


def _scan_apk():
    """Ищет маркеры SDK и моста в dex своего APK."""
    try:
        act = autoclass("org.kivy.android.PythonActivity")
        apk = act.mActivity.getApplicationInfo().sourceDir
        with zipfile.ZipFile(apk) as z:
            dexes = [n for n in z.namelist() if n.endswith(".dex")]
            sdk = any(MARKER_SDK in z.read(n) for n in dexes)
            bridge = any(MARKER_BRIDGE in z.read(n) for n in dexes)
        _diag.append(
            "SDK в dex: %s; AdBridge в dex: %s (dex: %d)"
            % ("да" if sdk else "НЕТ", "да" if bridge else "НЕТ", len(dexes))
        )
    except Exception as e:
        _diag.append("скан не удался: %s: %s" % (type(e).__name__, e))


def sdk_diagnostics():
    return "; ".join(_diag) or "dex не проверялись"


_Activity = autoclass("org.kivy.android.PythonActivity")


class _BridgeViaReflection:
    """Запасной доступ к AdBridge, если autoclass его не поднял."""

    def __init__(self, cls):
        self._cls = cls

    def _static(self, name):
        for m in self._cls.getMethods():
            if m.getName() == name:
                return m
        raise RuntimeError("метод " + name + " не найден")

    def load(self, context, ad_unit_id):
        self._static("load").invoke(None, context, ad_unit_id)

    def show(self, context):
        self._static("show").invoke(None, context)

    def getState(self):
        return str(self._static("getState").invoke(None))

    def getError(self):
        return str(self._static("getError").invoke(None))


_BRIDGE = None
try:
    _BRIDGE = autoclass("org.adspike.AdBridge")
    print("[android_ad] AdBridge через autoclass — основной путь")
except Exception:
    print("[android_ad] autoclass не поднял AdBridge:")
    print(traceback.format_exc())
    try:
        cls = _Activity.mActivity.getClassLoader().loadClass("org.adspike.AdBridge")
        _BRIDGE = _BridgeViaReflection(cls)
        print("[android_ad] AdBridge через loadClass + отражение — запасной путь")
    except Exception:
        _BRIDGE = None
        print("[android_ad] AdBridge недоступен:")
        print(traceback.format_exc())


class YandexRewardedAd:
    """Rewarded-реклама Yandex SDK 8 с колбэками в Kivy.

    Состояние моста опрашивается каждые 0.5 с и маппится на
    on_reward / on_error. Прямых вызовов SDK из pyjnius нет.
    """

    def __init__(self, on_reward, on_error):
        self._on_reward = on_reward
        self._on_error = on_error
        self._reward_fired = False
        self._prev_state = "idle"
        if _BRIDGE is None:
            _scan_apk()
        Clock.schedule_interval(self._poll_bridge, 0.5)
        Clock.schedule_once(lambda dt: self.preload(), 2.0)

    def preload(self):
        if _BRIDGE is None:
            self._on_error(
                "мост AdBridge не вкомпилирован в APK. Проверка: " + sdk_diagnostics()
            )
            return
        self._reward_fired = False
        try:
            state = _BRIDGE.getState()
            if state in ("loading", "ready", "showing"):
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
        if state == "rewarded":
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
