package huangplus.client.mixin;

import com.cobblemon.mod.common.client.gui.battle.subscreen.BattleMoveSelection;
import com.llamalad7.mixinextras.injector.v2.WrapWithCondition;
import huangplus.client.HuangSoundClient;
import net.minecraft.class_1144;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;

/** 双打先进入选目标界面。后面的返回和换位按钮也使用同一个方法，保持原声。 */
@Mixin(value = BattleMoveSelection.class, remap = false)
abstract class MoveSelectionMixin {
    @WrapWithCondition(method = "mousePrimaryClicked(DD)Z", remap = false, at = @At(value = "INVOKE", ordinal = 0,
        target = "Lcom/cobblemon/mod/common/client/gui/battle/subscreen/BattleMoveSelection;method_25354(Lnet/minecraft/class_1144;)V"))
    private boolean huangplus$keepClick(BattleMoveSelection menu, class_1144 manager, double x, double y) {
        for (var tile : menu.getMoveTiles()) {
            if (tile.isHovered(x, y)) return !tile.getSelectable() || !HuangSoundClient.playMoveSound(menu, manager);
        }
        return true;
    }
}
