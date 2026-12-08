import sys
import traceback

from kivy.clock import Clock


class FakeAd:
    """Заглушка для отладки логики на компьютере."""

    def __init__(self, on_reward, on_error):
        self.on_reward = on_reward

    def preload(self):
        pass

    def show(self):
        print("[FAKE AD] «ролик» просмотрен")
        Clock.schedule_once(lambda dt: self.on_reward(), 0.5)


class BrokenAd:
    """Приложение живёт, но пишет причину на экран вместо краша."""

    def __init__(self, on_error, message):
        try:
            from android_ad import sdk_diagnostics
            message = f"{message}. Проверка: {sdk_diagnostics()}"
        except Exception:
            pass
        self._report = lambda: on_error(message)

    def preload(self):
        Clock.schedule_once(lambda dt: self._report(), 0.1)

    def show(self):
        self.preload()


def get_ad_provider(on_reward, on_error):
    if sys.platform == "android":
        try:
            from android_ad import YandexRewardedAd
            return YandexRewardedAd(on_reward, on_error)
        except Exception as exc:
            print("[ads] провайдер рекламы не поднялся:")
            print(traceback.format_exc())
            return BrokenAd(on_error, f"реклама: {type(exc).__name__}: {exc}")
    return FakeAd(on_reward, on_error)
