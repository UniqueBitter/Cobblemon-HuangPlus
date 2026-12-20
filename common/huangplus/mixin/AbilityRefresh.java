package huangplus.mixin;

import com.cobblemon.mod.common.pokemon.Pokemon;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.gen.Invoker;

@Mixin(value = Pokemon.class, remap = false)
public interface AbilityRefresh {
    @Invoker("attemptAbilityUpdate")
    void huangplus$refreshAbility();
}
