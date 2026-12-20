package huangplus.mixin;

import com.cobblemon.mod.common.api.riding.behaviour.types.land.HorseBehaviour;
import com.cobblemon.mod.common.entity.pokemon.PokemonEntity;
import com.llamalad7.mixinextras.injector.ModifyReturnValue;
import huangplus.HuangPlus;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;

@Mixin(value = HorseBehaviour.class, remap = false)
abstract class WalkSpeedMixin {
    @ModifyReturnValue(method = "getWalkSpeed(Lcom/cobblemon/mod/common/entity/pokemon/PokemonEntity;)D",
            at = @At("RETURN"), remap = false)
    private double huangplus$walkSpeed(double original, PokemonEntity mount) {
        if (!HuangPlus.SPECIES.equals(mount.getPokemon().getSpecies().getResourceIdentifier())) return original;
        // 1.8.3 每刻超过目标时扣 0.03 格。补偿半个步长，使直行平均速度接近设定值。
        return HuangPlus.walkSpeed(mount.method_37908().field_9236) / 20.0 + .015;
    }
}
