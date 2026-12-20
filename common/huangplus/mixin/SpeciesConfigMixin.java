package huangplus.mixin;

import com.cobblemon.mod.common.api.pokemon.PokemonSpecies;
import com.cobblemon.mod.common.pokemon.Species;
import huangplus.HuangPlus;
import net.minecraft.class_2960;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

import java.io.BufferedReader;

/** 只在服务端物种解析时替换自己的定义，随后由本体初始化招式、对战数据并同步。 */
@Mixin(value = PokemonSpecies.class, remap = false)
abstract class SpeciesConfigMixin {
    @Inject(method = "parse(Ljava/io/BufferedReader;Lnet/minecraft/class_2960;)Lcom/cobblemon/mod/common/pokemon/Species;",
            at = @At("HEAD"), cancellable = true)
    private void huangplus$parse(BufferedReader reader, class_2960 id, CallbackInfoReturnable<Species> result) {
        if (!HuangPlus.SPECIES.equals(id) || HuangPlus.config() == null) return;
        try {
            Species entry = PokemonSpecies.INSTANCE.getGson().fromJson(HuangPlus.config().species(),Species.class);
            if (entry != null) result.setReturnValue(entry);
        } catch (RuntimeException ex) {
            System.getLogger("huangplus").log(System.Logger.Level.ERROR,
                    "自定义物种参数无法解析，使用内置物种数据。请检查 config/huangplus.json。",ex);
        }
    }
}
