package huangplus.client;

import com.cobblemon.mod.common.client.entity.PokemonClientDelegate;
import com.cobblemon.mod.common.client.gui.battle.subscreen.BattleActionSelection;
import com.cobblemon.mod.common.client.render.models.blockbench.animation.ActiveAnimation;
import com.cobblemon.mod.common.client.render.models.blockbench.animation.PrimaryAnimation;
import com.cobblemon.mod.common.client.render.models.blockbench.bedrock.animation.BedrockActiveAnimation;
import com.cobblemon.mod.common.entity.pokemon.PokemonEntity;
import huangplus.HuangPlus;
import huangplus.SpeciesUpdate;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientEntityEvents;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayConnectionEvents;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;
import net.minecraft.class_1109;
import net.minecraft.class_1144;
import net.minecraft.class_2960;
import net.minecraft.class_3414;
import net.minecraft.class_638;

import java.util.IdentityHashMap;
import java.util.Map;

/** 按本地 1.21.1 的 Fabric intermediary 名称直接编译。仅在客户端加载。 */
public final class HuangSoundClient implements ClientModInitializer {
    private static final class_2960 SPECIES = class_2960.method_60655("cobblemon", "huangplus");
    private static final class_3414 SWING = class_3414.method_47908(
        class_2960.method_60655("cobblemon", "pokemon.huangplus.attack"));
    private final Map<PokemonEntity, SoundState> tracked = new IdentityHashMap<>();

    /** 仅替换本地玩家当前出招个体的按钮声。招式选择和发包仍完全交给本体。 */
    public static boolean playMoveSound(BattleActionSelection menu, class_1144 manager) {
        var active = menu.getRequest().getActivePokemon();
        if (menu.getBattleGUI().getActor() != active.getActor()) return false;
        var current = active.getBattlePokemon();
        if (current == null) return false;
        String species = current.getProperties().getSpecies();
        if (!"huangplus".equalsIgnoreCase(species) && !SPECIES.toString().equalsIgnoreCase(species)) return false;
        // 按钮声靠近听者，音量低于随后战场中出招的声音。
        manager.method_4873(class_1109.method_4757(SWING, 1.0F, 0.32F));
        return true;
    }

    @Override
    public void onInitializeClient() {
        ClientPlayNetworking.registerGlobalReceiver(HuangPlus.WalkSpeed.ID, (packet, context) -> {
            HuangPlus.setServerSpeed(packet.value());
            refreshDimensions(context.client().field_1687);
        });
        ClientPlayNetworking.registerGlobalReceiver(SpeciesUpdate.ID, (packet, context) -> {
            // 单机客户端与内置服务端共享物种，不能用网络精简数据覆盖服务端字段。
            if (context.client().method_1496()) HuangPlus.setServerSpeed(packet.walkSpeed());
            else packet.applyRemote();
            refreshDimensions(context.client().field_1687);
        });
        ClientPlayConnectionEvents.DISCONNECT.register((handler, client) -> HuangPlus.setServerSpeed(Double.NaN));
        ClientEntityEvents.ENTITY_LOAD.register((entity, world) -> {
            if (entity instanceof PokemonEntity pokemon) tracked.put(pokemon, null);
        });
        ClientEntityEvents.ENTITY_UNLOAD.register((entity, world) -> tracked.remove(entity));
        ClientTickEvents.END_WORLD_TICK.register(this::tick);
    }

    private static void refreshDimensions(class_638 world) {
        if (world == null) return;
        for (var entity : world.method_18112()) {
            if (entity instanceof PokemonEntity p && SPECIES.equals(p.getPokemon().getSpecies().getResourceIdentifier()))
                p.method_18382();
        }
    }

    private static String activeClip(PokemonClientDelegate delegate) {
        ActiveAnimation action = delegate.getPrimaryAnimation();
        while (action instanceof PrimaryAnimation primary) action = primary.getAnimation();
        if (!(action instanceof BedrockActiveAnimation bedrock)) return "";
        String name = bedrock.getAnimation().getName();
        return name == null ? "" : name.substring(name.lastIndexOf('.') + 1);
    }

    private void tick(class_638 world) {
        var it = tracked.entrySet().iterator();
        while (it.hasNext()) {
            var entry = it.next();
            PokemonEntity entity = entry.getKey();
            if (entity.method_31481() || entity.method_37908() != world) {
                it.remove();
                continue;
            }
            if (!SPECIES.equals(entity.getPokemon().getSpecies().getResourceIdentifier())) {
                // 等待首个同步包。其他已确定物种不再跟踪。
                if (!entity.method_5841().method_12789(PokemonEntity.getSPECIES()).isEmpty()) it.remove();
                continue;
            }
            if (!(entity.getDelegate() instanceof PokemonClientDelegate delegate)) continue;
            SoundState state = entry.getValue();
            if (state == null) {
                state = new SoundState();
                entry.setValue(state);
            }
            int beam = entity.getBeamMode();
            boolean down = entity.method_5841().method_12789(PokemonEntity.getDYING_EFFECTS_STARTED())
                || entity.field_6213 > 0 || entity.method_6032() <= 0
                || (beam == 3 && entity.getPokemon().isFainted());
            String event = state.advance(beam, entity.method_6139() != null, down,
                delegate.getPlayedSendOutSound(), entity.method_5701(), activeClip(delegate));
            if (event == null) continue;
            var id = class_2960.method_60655("cobblemon", "pokemon.huangplus." + event);
            // 在原位置播放，精灵被收回或消失后仍能完整听到尾音。
            world.method_8486(entity.method_23317(), entity.method_23318(), entity.method_23321(),
                class_3414.method_47908(id), entity.method_5634(), 1.0F, 1.0F, false);
        }
    }
}
