package huangplus;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.command.v2.CommandRegistrationCallback;
import net.fabricmc.fabric.api.networking.v1.PayloadTypeRegistry;
import net.fabricmc.fabric.api.networking.v1.ServerPlayConnectionEvents;
import net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking;
import net.fabricmc.loader.api.FabricLoader;
import net.minecraft.class_2960;
import net.minecraft.class_8710;
import net.minecraft.class_9139;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;

public final class HuangPlus implements ModInitializer {
    public static final class_2960 SPECIES = class_2960.method_60655("cobblemon","huangplus");
    private static final System.Logger LOG = System.getLogger("huangplus");
    private static volatile SpeciesConfig config;
    private static volatile double remoteWalk = Double.NaN;

    @Override
    public void onInitialize() {
        Path file = configFile();
        try {
            config = readConfig();
            LOG.log(System.Logger.Level.INFO,"已读取 Huang_Plus 配置 " + file);
        } catch (IOException | RuntimeException e) {
            LOG.log(System.Logger.Level.ERROR,"无法读取 "+file+"，本次使用内置默认值，原文件保留。",e);
        }
        CommandRegistrationCallback.EVENT.register((dispatcher,registries,environment) ->
                ReloadCommand.register(dispatcher));
        SpeciesUpdate.register();
        // 首次登录时，物种数据由 Cobblemon 同步，单独传递联机客户端缺少的骑乘步速。
        PayloadTypeRegistry.playS2C().register(WalkSpeed.ID, class_9139.method_56437(
            (buf, packet) -> buf.writeDouble(packet.value()), buf -> new WalkSpeed(buf.readDouble())));
        ServerPlayConnectionEvents.JOIN.register((handler,sender,server) -> {
            if (ServerPlayNetworking.canSend(handler,WalkSpeed.ID)) {
                sender.sendPacket(new WalkSpeed(walkSpeed(false)));
            }
        });
    }

    static Path configFile() {
        return FabricLoader.getInstance().getConfigDir().resolve("huangplus.json");
    }

    static SpeciesConfig readConfig() throws IOException {
        JsonObject base = read("huangplus","data/cobblemon/species/custom/huangplus.json");
        JsonObject lang = read("cobblemon","assets/cobblemon/lang/zh_cn.json");
        return SpeciesConfig.load(configFile(),base,lang);
    }

    static void commit(SpeciesConfig next) { config = next; }

    private static JsonObject read(String mod,String asset) throws IOException {
        Path path = FabricLoader.getInstance().getModContainer(mod).orElseThrow()
                .findPath(asset).orElseThrow(() -> new IOException("找不到 "+asset));
        return JsonParser.parseString(Files.readString(path)).getAsJsonObject();
    }

    public static SpeciesConfig config() { return config; }

    public static double walkSpeed(boolean client) {
        double speed = remoteWalk;
        if (client && Double.isFinite(speed)) return speed;
        return config == null ? SpeciesConfig.PLAYER_WALK : config.walkSpeed();
    }

    public static void setServerSpeed(double speed) {
        remoteWalk = speed >= .5 && speed <= 12 ? speed : Double.NaN;
    }

    public record WalkSpeed(double value) implements class_8710 {
        public static final class_9154<WalkSpeed> ID =
                new class_9154<>(class_2960.method_60655("huangplus","walk_speed"));
        @Override public class_9154<WalkSpeed> method_56479() { return ID; }
    }
}
