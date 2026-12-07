import sys

from kivy.app import App
from kivy.clock import Clock
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label

from ads import get_ad_provider

DAILY_LIMIT = 3


class SpikeApp(App):
    def build(self):
        self.rewards_today = 0
        self.status = Label(text="Спайк: кнопка -> ролик -> награда")
        self.btn = Button(text="Посмотреть рекламу",
                          on_press=self.on_watch,
                          size_hint=(1, None), height=64)
        self.reward_label = Label(text="Наград: 0")

        self.ad = get_ad_provider(self.on_reward, self.on_ad_error)
        self.ad.preload()

        root = BoxLayout(orientation="vertical", padding=20, spacing=20)
        root.add_widget(self.status)
        root.add_widget(self.btn)
        root.add_widget(self.reward_label)
        return root

    def on_watch(self, *_):
        if self.rewards_today >= DAILY_LIMIT:
            self.status.text = "Больше наград на сегодня"
            return
        self.btn.disabled = True
        self.status.text = "Ролик идёт..."
        self.ad.show()

    def on_reward(self):
        self.rewards_today += 1
        self.reward_label.text = "Награда получена! Всего: {}".format(self.rewards_today)
        self.status.text = "Готово к следующему просмотру"
        self.btn.disabled = False

    def on_ad_error(self, message):
        self.status.text = "Реклама недоступна: {}".format(message)
        self.btn.disabled = False
        Clock.schedule_once(lambda dt: self.ad.preload(), 1)


if __name__ == "__main__":
    SpikeApp().run()
