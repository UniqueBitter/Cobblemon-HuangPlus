package huangplus;

import com.cobblemon.mod.common.Cobblemon;
import com.cobblemon.mod.common.api.abilities.Abilities;
import com.cobblemon.mod.common.api.moves.Moves;
import com.cobblemon.mod.common.api.pokemon.PokemonSpecies;
import com.cobblemon.mod.common.api.pokemon.egg.EggGroup;
import com.cobblemon.mod.common.api.types.ElementalTypes;
import com.cobblemon.mod.common.battles.BattleRegistry;
import com.cobblemon.mod.common.battles.runner.ShowdownService;
import com.cobblemon.mod.common.entity.pokemon.PokemonEntity;
import com.cobblemon.mod.common.entity.pokemon.PokemonServerDelegate;
import com.cobblemon.mod.common.pokemon.Pokemon;
import com.cobblemon.mod.common.pokemon.Species;
import com.google.gson.JsonObject;
import com.mojang.brigadier.CommandDispatcher;
import huangplus.mixin.AbilityRefresh;
import net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking;
import net.minecraft.class_2168;
import net.minecraft.class_2170;
import net.minecraft.class_2561;
import net.minecraft.server.MinecraftServer;

import java.io.IOException;
import java.nio.file.Files;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.IdentityHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Objects;

final class ReloadCommand {
    private static final System.Logger LOG = System.getLogger("huangplus");

    static void register(CommandDispatcher<class_2168> dispatcher) {
        dispatcher.register(class_2170.method_9247("huangplus").requires(source -> {
            var player = source.method_44023();
            return source.method_9259(2) ||
                    (player != null && source.method_9211().method_19466(player.method_7334()));
        }).then(class_2170.method_9247("reload").executes(ctx -> run(ctx.getSource()))));
    }

    private static int run(class_2168 source) {
        MinecraftServer server = source.method_9211();
        SpeciesConfig next;
        Species target;
        Refresh refresh;
        try {
            if (!Files.isRegularFile(HuangPlus.configFile()))
                throw new IOException("找不到 config/huangplus.json");
            next = HuangPlus.readConfig();
            target = PokemonSpecies.getByIdentifier(HuangPlus.SPECIES);
            if (target == null) throw new IllegalStateException("未找到 Huang_Plus 物种");
            SpeciesConfig old = HuangPlus.config();
            if (next.equals(old)) {
                source.method_9226(() -> class_2561.method_43470("Huang_Plus 配置已读取，内容没有变化。"),false);
                return 1;
            }
            Species candidate = prepare(next.species());
            boolean abilitiesChanged = old == null ||
                    !old.species().get("abilities").equals(next.species().get("abilities"));
            boolean statsChanged = !target.getBaseStats().equals(candidate.getBaseStats());
            boolean sizeChanged = target.getBaseScale() != candidate.getBaseScale();
            String before = showdown(target), after = showdown(candidate);
            if ((!before.equals(after) || abilitiesChanged) && inBattle(server))
                throw new IllegalStateException("Huang_Plus 正在对战，结束这场对战后再执行指令");
            refresh = new Refresh(server,target,statsChanged,abilitiesChanged,sizeChanged);
            replace(target,candidate,before,after);
            HuangPlus.commit(next);
        } catch (IOException | RuntimeException error) {
            LOG.log(System.Logger.Level.WARNING,"Huang_Plus 重载失败",error);
            String detail = Objects.toString(error.getMessage(),error.getClass().getSimpleName());
            source.method_9213(class_2561.method_43470("Huang_Plus 重载失败，保留原配置。"
                    + detail.substring(0,Math.min(detail.length(),180))));
            return 0;
        }

        int warnings = refresh.apply();
        var packet = new SpeciesUpdate(target,next.walkSpeed());
        for (var player : server.method_3760().method_14571()) {
            try {
                if (server.method_19466(player.method_7334())) {
                    // 内置服与房主共享物种，只刷新步速和客户端碰撞箱。
                    HuangPlus.setServerSpeed(next.walkSpeed());
                    if (ServerPlayNetworking.canSend(player,HuangPlus.WalkSpeed.ID))
                        ServerPlayNetworking.send(player,new HuangPlus.WalkSpeed(next.walkSpeed()));
                } else if (ServerPlayNetworking.canSend(player,SpeciesUpdate.ID)) {
                    ServerPlayNetworking.send(player,packet);
                } else {
                    if (ServerPlayNetworking.canSend(player,HuangPlus.WalkSpeed.ID))
                        ServerPlayNetworking.send(player,new HuangPlus.WalkSpeed(next.walkSpeed()));
                    warnings++;
                }
            } catch (RuntimeException ex) {
                warnings++;
                LOG.log(System.Logger.Level.WARNING,"Huang_Plus 客户端同步失败",ex);
            }
        }
        String status = "Huang_Plus 已重载，步行速度 "+next.walkSpeed()+" 格/秒，"
                +next.species().getAsJsonArray("moves").size()+" 条招式学习记录。";
        source.method_9226(() -> class_2561.method_43470(status),false);
        if (warnings>0) source.method_9213(class_2561.method_43470(
                "有个体或客户端未同步，请确认双方模组版本一致后重新进入世界。"));
        return 1;
    }

    /** 解析独立候选对象，先检查本体可能静默忽略的 ID。 */
    private static Species prepare(JsonObject data) {
        for (String key : List.of("primaryType","secondaryType")) {
            if (data.has(key) && ElementalTypes.get(data.get(key).getAsString()) == null)
                throw new IllegalArgumentException("找不到属性 "+data.get(key));
        }
        if (data.get("primaryType").equals(data.get("secondaryType")))
            throw new IllegalArgumentException("主副属性重复，单属性请将副属性留空");
        for (var group : data.getAsJsonArray("eggGroups")) {
            try { EggGroup.valueOf(group.getAsString().toUpperCase(Locale.ROOT)); }
            catch (IllegalArgumentException ex) { throw new IllegalArgumentException("找不到蛋群 "+group); }
        }
        for (var value : data.getAsJsonArray("abilities")) {
            String id = value.getAsString().replaceFirst("^h:","");
            if (Abilities.get(id) == null) throw new IllegalArgumentException("找不到特性 "+id);
        }
        for (var value : data.getAsJsonArray("moves")) {
            String id = value.getAsString().split(":",2)[1];
            if (Moves.getByName(id)==null) throw new IllegalArgumentException("找不到招式 "+id);
        }
        Species species = PokemonSpecies.INSTANCE.getGson().fromJson(data,Species.class);
        species.setResourceIdentifier(HuangPlus.SPECIES);
        species.initialize();
        species.resolveEvolutionMoves$common();
        return species;
    }

    private static String showdown(Species species) {
        return PokemonSpecies.INSTANCE.getGson().toJson(new PokemonSpecies.ShowdownSpecies(species,null));
    }

    private static boolean inBattle(MinecraftServer server) {
        for (var player : server.method_3760().method_14571()) {
            var battle = BattleRegistry.getBattleByParticipatingPlayer(player);
            if (battle == null || battle.getEnded()) continue;
            for (var actor : battle.getActors()) for (var entry : actor.getPokemonList()) {
                if (HuangPlus.SPECIES.equals(entry.getOriginalPokemon().getSpecies().getResourceIdentifier()))
                    return true;
            }
        }
        return false;
    }

    private static void replace(Species target, Species candidate, String before, String after) {
        Species backup = new Species();
        SpeciesUpdate.copy(backup,target,true);
        var stats = SpeciesUpdate.riding(target);
        var original = new HashMap<>(stats);
        var updated = SpeciesUpdate.riding(candidate);
        boolean battleChanged = !before.equals(after);
        try {
            // 保留原来的座位、控制器和乘客，避免重载将玩家强制卸下。
            stats.putAll(updated);
            SpeciesUpdate.copy(target,candidate,true);
            if (battleChanged)
                ShowdownService.Companion.getService().sendRegistryData(Map.of("huangplus",after),"species");
        } catch (RuntimeException ex) {
            SpeciesUpdate.copy(target,backup,true);
            stats.putAll(original);
            if (battleChanged) {
                try {
                    ShowdownService.Companion.getService().sendRegistryData(Map.of("huangplus",before),"species");
                } catch (RuntimeException restore) { ex.addSuppressed(restore); }
            }
            throw ex;
        }
    }

    /** 只有种族值、特性或体型变化时才遍历已加载的个体。绝不重置当前四招。 */
    private static final class Refresh {
        private final IdentityHashMap<Pokemon,Integer> previousMax = new IdentityHashMap<>();
        private final List<PokemonEntity> entities = new ArrayList<>();
        private final boolean stats,abilities,size;

        Refresh(MinecraftServer server, Species target, boolean stats, boolean abilities, boolean size) {
            this.stats=stats;
            this.abilities=abilities;
            this.size=size;
            if (!stats && !abilities && !size) return;
            if (stats || abilities) {
                var storage = Cobblemon.INSTANCE.getStorage();
                for (var player : server.method_3760().method_14571()) {
                    for (Pokemon p : storage.getParty(player)) track(p,target);
                    for (Pokemon p : storage.getPC(player)) track(p,target);
                }
            }
            for (var world : server.method_3738()) for (var entity : world.method_27909()) {
                if (entity instanceof PokemonEntity pokemon && pokemon.getPokemon().getSpecies()==target) {
                    entities.add(pokemon);
                    if (stats || abilities) track(pokemon.getPokemon(),target);
                }
            }
        }

        private void track(Pokemon pokemon,Species target) {
            if (pokemon!=null && pokemon.getSpecies()==target)
                previousMax.putIfAbsent(pokemon,pokemon.getMaxHealth());
        }

        int apply() {
            int errors=0;
            for (var entry : previousMax.entrySet()) {
                try {
                    Pokemon p=entry.getKey();
                    int oldMax=entry.getValue(), hp=p.getCurrentHealth(), max=p.getMaxHealth();
                    if (stats && oldMax>0 && max!=oldMax && hp>0)
                        p.setCurrentHealth(Math.min(max,Math.max(1,Math.round((float)hp*max/oldMax))));
                    if (abilities) ((AbilityRefresh)(Object)p).huangplus$refreshAbility();
                } catch (RuntimeException ex) {
                    LOG.log(System.Logger.Level.WARNING,"个体属性刷新失败",ex);
                    errors++;
                }
            }
            for (PokemonEntity entity : entities) {
                try {
                    if (size) entity.method_18382();
                    if (stats && entity.getDelegate() instanceof PokemonServerDelegate delegate) {
                        delegate.updateAttributes(entity.getPokemon());
                        delegate.setAcknowledgedHPValue(-1);
                        delegate.updateHealth(entity.getPokemon());
                    }
                } catch (RuntimeException ex) {
                    LOG.log(System.Logger.Level.WARNING,"场上实体刷新失败",ex);
                    errors++;
                }
            }
            return errors;
        }
    }
}
