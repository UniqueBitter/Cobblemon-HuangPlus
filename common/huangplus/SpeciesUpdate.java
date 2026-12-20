package huangplus;

import com.cobblemon.mod.common.api.pokemon.PokemonSpecies;
import com.cobblemon.mod.common.api.riding.RidingStyle;
import com.cobblemon.mod.common.api.riding.stats.RidingStat;
import com.cobblemon.mod.common.pokemon.Species;
import kotlin.ranges.IntRange;
import net.fabricmc.fabric.api.networking.v1.PayloadTypeRegistry;
import net.minecraft.class_2960;
import net.minecraft.class_8710;
import net.minecraft.class_9139;

import java.util.Map;

/** 使用本体的单物种编解码器。整张物种注册表不能拿来发送单条增量。 */
public record SpeciesUpdate(Species definition, double walkSpeed) implements class_8710 {
    public static final class_9154<SpeciesUpdate> ID =
            new class_9154<>(class_2960.method_60655("huangplus","species_update"));
    @Override public class_9154<SpeciesUpdate> method_56479() { return ID; }

    public interface Fields {
        void huangplus$copyFields(Species source, boolean server);
    }

    static void register() {
        PayloadTypeRegistry.playS2C().register(ID, class_9139.method_56437((buffer,update) -> {
            buffer.writeDouble(update.walkSpeed());
            update.definition().encode(buffer);
        },buffer -> {
            double walk = buffer.readDouble();
            Species data = new Species();
            data.setResourceIdentifier(HuangPlus.SPECIES);
            data.decode(buffer);
            return new SpeciesUpdate(data,walk);
        }));
    }

    static Map<RidingStat,IntRange> riding(Species species) {
        return species.getRiding().getBehaviours().get(RidingStyle.LAND).getStats();
    }

    static void copy(Species target, Species source, boolean server) {
        ((Fields)(Object)target).huangplus$copyFields(source,server);
    }

    public void applyRemote() {
        Species target = PokemonSpecies.getByIdentifier(HuangPlus.SPECIES);
        if (target == null) return;
        riding(target).putAll(riding(definition));
        copy(target,definition,false);
        HuangPlus.setServerSpeed(walkSpeed);
    }
}
