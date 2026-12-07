import sys
from kivy.clock import Clock


class FakeAd:
    """Заглушка для отладки логики на компьютере."""

    def __init__(self, on_reward, on_error):
        self.on_reward = on_reward

    def preload(self):
        pass

    def show(self):
        print("[FAKE AD] ролик просмотрен")
        Clock.schedule_once(lambda dt: self.on_reward(), 0.5)


def get_ad_provider(on_reward, on_error):
    if sys.platform == "android":
        from android_ad import YandexRewardedAd
        return YandexRewardedAd(on_reward, on_error)
    return FakeAd(on_reward, on_error)
