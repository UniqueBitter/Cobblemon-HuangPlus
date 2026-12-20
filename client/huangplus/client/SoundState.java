package huangplus.client;

/** 每个实体独立计时，20 刻约为一秒。 */
final class SoundState {
    private boolean fainted, wasSending;
    private int releaseAge = -1, openTicks, recallTicks, drawTicks, suppressDraw;

    String advance(int beam, boolean owned, boolean down, boolean ballOpened, boolean silent, String clip) {
        if (fainted) return null;
        if (down || "faint".equals(clip)) {
            fainted = true;
            return silent ? null : "faint";
        }
        if (suppressDraw > 0) suppressDraw--;
        if (beam == 3) {
            // 先收回光束，约 0.6 秒后模型消失。入鞘的卡扣在音频第 0.35 秒。
            releaseAge = -1;
            wasSending = false;
            drawTicks = 0;
            return ++recallTicks == 5 && owned && !silent ? "recall" : null;
        }
        recallTicks = 0;
        boolean sending = beam == 1 || beam == 2;
        if (sending && !wasSending && (beam == 1 || owned)) {
            releaseAge = 0;
            openTicks = 0;
        }
        wasSending = sending;
        drawTicks = "draw".equals(clip) ? drawTicks + 1 : 0;
        if (releaseAge >= 0) {
            // 飞行中的球会暂时将精灵静音，不能把此时的开球信号当成已播完。
            if (++releaseAge > 30) {
                releaseAge = -1;
                return null;
            }
            if (openTicks == 0 && !ballOpened && beam != 2 && releaseAge <= 10) return null;
            if (silent || ++openTicks <= 3) return null;
            releaseAge = -1;
            suppressDraw = 60;
            return "cry";
        }
        // 已在场上行走的个体进入战斗，在手触到剑柄时起音。普通叫声不重复拔剑。
        if (drawTicks == 15 && suppressDraw == 0 && !silent) {
            suppressDraw = 60;
            return "cry";
        }
        return null;
    }
}
