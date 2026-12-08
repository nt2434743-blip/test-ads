package org.adspike;

import android.app.Activity;
import android.content.Context;

import com.yandex.mobile.ads.common.AdRequest;
import com.yandex.mobile.ads.common.AdRequestError;
import com.yandex.mobile.ads.common.AdError;
import com.yandex.mobile.ads.common.ImpressionData;
import com.yandex.mobile.ads.rewarded.Reward;
import com.yandex.mobile.ads.rewarded.RewardedAd;
import com.yandex.mobile.ads.rewarded.RewardedAdEventListener;
import com.yandex.mobile.ads.rewarded.RewardedAdLoadListener;
import com.yandex.mobile.ads.rewarded.RewardedAdLoader;

/** Мост Python -> Yandex Mobile Ads SDK 8.
 * Слушатели и выбор перегрузки loadAd разрешает Java-компилятор,
 * pyjnius в этом процессе не участвует. Python вызывает только
 * статические методы и опрашивает getState(). */
public class AdBridge {

    public static volatile String state = "idle";
    public static volatile String lastError = "";
    public static volatile boolean rewardGiven = false;

    private static RewardedAd ad = null;

    public static void load(final Context context, final String adUnitId) {
        state = "loading";
        lastError = "";
        rewardGiven = false;
        ad = null;

        RewardedAdLoader loader = new RewardedAdLoader(context);
        loader.loadAd(
            new AdRequest.Builder(adUnitId).build(),
            new RewardedAdLoadListener() {
                @Override
                public void onAdLoaded(RewardedAd loadedAd) {
                    ad = loadedAd;
                    loadedAd.setAdEventListener(new RewardedAdEventListener() {
                        @Override
                        public void onAdShown() {
                            state = "showing";
                        }

                        @Override
                        public void onAdFailedToShow(AdError error) {
                            lastError = String.valueOf(error);
                            state = "failed_show";
                        }

                        @Override
                        public void onAdDismissed() {
                            state = rewardGiven ? "rewarded" : "dismissed";
                        }

                        @Override
                        public void onAdClicked() {
                        }

                        @Override
                        public void onAdImpression(ImpressionData impressionData) {
                        }

                        @Override
                        public void onRewarded(Reward reward) {
                            rewardGiven = true;
                        }
                    });
                    state = "ready";
                }

                @Override
                public void onAdFailedToLoad(AdRequestError error) {
                    lastError = String.valueOf(error);
                    state = "failed_load";
                }
            });
    }

    public static void show(Activity context) {
        RewardedAd current = ad;
        if (current != null) {
            state = "showing";
            current.show(context);
        }
    }

    public static String getState() {
        return state;
    }

    public static String getError() {
        return lastError;
    }
}
