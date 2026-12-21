package huangplus.client;

import com.cobblemon.mod.common.client.render.player.MountedPlayerRenderer;
import com.cobblemon.mod.common.entity.pokemon.PokemonEntity;
import huangplus.HuangPlus;
import net.minecraft.class_1007;
import net.minecraft.class_630;
import net.minecraft.class_742;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** 只在当前骑手的渲染期间借用 Cobblemon 的部件表。 */
public final class RiderPose implements AutoCloseable {
    private final class_630 head, hat;
    private final float headRoll, hatRoll;
    private final Map<String, class_630> previousParts;
    private final boolean previousRoot;

    public static RiderPose begin(class_1007 renderer, class_742 player) {
        if (!(player.method_5854() instanceof PokemonEntity mount)
                || !HuangPlus.SPECIES.equals(mount.getPokemon().getSpecies().getResourceIdentifier())) {
            return null;
        }
        var model = renderer.method_4038();
        return new RiderPose(model.field_3398, model.field_3394);
    }

    RiderPose(class_630 head, class_630 hat) {
        this.head = head;
        this.hat = hat;
        headRoll = head.field_3674;
        hatRoll = hat.field_3674;
        previousRoot = MountedPlayerRenderer.shouldApplyRootAnimation;
        var parts = MountedPlayerRenderer.relevantPartsByName;
        previousParts = new LinkedHashMap<>(parts);
        // 1.8.3 在表中只剩虚拟根时才绑定当前模型，避免用到另一种手臂宽度的玩家部件。
        var root = new class_630(List.of(), Map.of());
        parts.clear();
        parts.put("body", root);
    }

    @Override
    public void close() {
        // 原版会重算俯仰和朝向，但不会重置头部侧倾。保留其他模组原有的角度。
        head.field_3674 = headRoll;
        hat.field_3674 = hatRoll;
        var parts = MountedPlayerRenderer.relevantPartsByName;
        parts.clear();
        parts.putAll(previousParts);
        MountedPlayerRenderer.shouldApplyRootAnimation = previousRoot;
    }
}
