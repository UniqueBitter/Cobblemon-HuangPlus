package huangplus.client.mixin;

import com.cobblemon.mod.common.client.gui.battle.subscreen.BattleMoveSelection;
import com.llamalad7.mixinextras.injector.v2.WrapWithCondition;
import huangplus.client.HuangSoundClient;
import net.minecraft.class_1144;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;

/** 单打只在有效招式通过可选性检查后，替换这一处播放按钮声的调用。 */
@Mixin(value = BattleMoveSelection.MoveTile.class, remap = false)
abstract class MoveTileMixin {
    @WrapWithCondition(method = "onClick()V", remap = false, at = @At(value = "INVOKE",
        target = "Lcom/cobblemon/mod/common/client/gui/battle/subscreen/BattleMoveSelection;method_25354(Lnet/minecraft/class_1144;)V"))
    private boolean huangplus$keepClick(BattleMoveSelection menu, class_1144 manager) {
        return !HuangSoundClient.playMoveSound(menu, manager);
    }
}
