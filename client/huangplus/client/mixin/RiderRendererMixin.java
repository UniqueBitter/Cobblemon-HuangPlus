package huangplus.client.mixin;

import com.llamalad7.mixinextras.injector.wrapmethod.WrapMethod;
import com.llamalad7.mixinextras.injector.wrapoperation.Operation;
import huangplus.client.RiderPose;
import net.minecraft.class_1007;
import net.minecraft.class_4587;
import net.minecraft.class_4597;
import net.minecraft.class_630;
import net.minecraft.class_742;
import org.spongepowered.asm.mixin.Mixin;

@Mixin(value = class_1007.class, remap = false)
abstract class RiderRendererMixin {
    @WrapMethod(method = "method_4215(Lnet/minecraft/class_742;FFLnet/minecraft/class_4587;Lnet/minecraft/class_4597;I)V",
            remap = false, require = 1)
    private void huangplus$renderPlayer(class_742 player, float yaw, float tickDelta, class_4587 matrices,
                                       class_4597 consumers, int light, Operation<Void> original) {
        try (var pose = RiderPose.begin((class_1007) (Object) this, player)) {
            original.call(player, yaw, tickDelta, matrices, consumers, light);
        }
    }

    // 第一人称绘制单只手时也会在同一套玩家模型上计算完整骑姿。
    @WrapMethod(method = "method_23205(Lnet/minecraft/class_4587;Lnet/minecraft/class_4597;ILnet/minecraft/class_742;Lnet/minecraft/class_630;Lnet/minecraft/class_630;)V",
            remap = false, require = 1)
    private void huangplus$renderHand(class_4587 matrices, class_4597 consumers, int light, class_742 player,
                                     class_630 arm, class_630 sleeve, Operation<Void> original) {
        try (var pose = RiderPose.begin((class_1007) (Object) this, player)) {
            original.call(matrices, consumers, light, player, arm, sleeve);
        }
    }
}
