package huangplus.client.mixin;

import com.cobblemon.mod.common.client.gui.battle.subscreen.BattleMoveSelection;
import com.cobblemon.mod.common.client.gui.battle.subscreen.BattleTargetSelection;
import com.llamalad7.mixinextras.injector.v2.WrapWithCondition;
import huangplus.client.HuangSoundClient;
import net.minecraft.class_1144;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;

/** 畴锋的 Asymmetric Battles 会从招式页直接提交唯一目标。正常双打另点目标时不再挥剑。 */
@Mixin(value = BattleTargetSelection.TargetTile.class, remap = false)
abstract class AutoTargetMixin {
    @WrapWithCondition(method = "onClick()V", remap = false, at = @At(value = "INVOKE",
        target = "Lcom/cobblemon/mod/common/client/gui/battle/subscreen/BattleTargetSelection;method_25354(Lnet/minecraft/class_1144;)V"))
    private boolean huangplus$keepTargetClick(BattleTargetSelection targets, class_1144 manager) {
        if (!(targets.getBattleGUI().getCurrentActionSelection() instanceof BattleMoveSelection moves)) return true;
        if (targets.getRequest() != moves.getRequest() || targets.getMove().getDisabled()) return true;
        return !HuangSoundClient.playMoveSound(targets, manager);
    }
}
