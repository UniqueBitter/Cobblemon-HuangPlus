# Huang_Plus

适用于「宝可梦：畴锋」的 Fabric 附属模组，按 Minecraft 1.21.1、Fabric API 和 Cobblemon 1.8.3 制作。模组直接提供物种数据和客户端资源，不修改本体。

[下载 1.5.2 模组](build/huangplus-1.5.2+1.21.1.jar?raw=true) · [中文配置示例](build/huangplus.json) · [Blockbench 工程](build/Huang_Plus-1.4.0.bbmodel?raw=true) · [招式表](招式表.csv)

## 安装与获取

关闭游戏后，将 `build/huangplus-1.5.2+1.21.1.jar` 放入实例的 `mods` 目录。联机时建议服务端和每位玩家的客户端安装同一版本，启动后生效。升级时移除旧版附属模组，保留 Cobblemon 本体。

本机客户端目录为 `D:\MC\snow\.minecraft\versions\宝可梦：畴锋\mods`。

用有权限的账号任选一条指令。第一条将个体送入队伍，第二条在身边生成。

```mcfunction
/pokegive huangplus level=100 ability=intrepidsword
/pokespawn huangplus level=50
```

要获得使用荒玥皮肤的闪光个体，输入 `/pokegive huangplus shiny level=100`。

## 修改配置

本机配置在 `D:\MC\snow\.minecraft\versions\宝可梦：畴锋\config\huangplus.json`。首次启动自动生成。将修改保存为 UTF-8，在游戏聊天栏执行以下指令，无需重启。

```mcfunction
/huangplus reload
```

单人存档房主可直接使用。联机时编辑服务端同名配置，由权限等级 2 及以上的管理员或服务端控制台执行。重载成功会显示步行速度和招式学习记录数。已打开的详情页可关闭再打开。若 Huang_Plus 正在参加对战，请在战斗结束后更改影响对战的属性。

指令只更新 Huang_Plus，保留当前四招和骑乘座位。队伍、在线玩家的电脑和场上个体会按原比例换算 HP，濒死者仍为 0。变更特性时使用本体的特性槽位规则，已强制指定的特性保持原值。

| 配置项 | 使用方法 |
|---|---|
| 骑乘 | 步行速度按格/秒填写，范围 0.5～12。默认 4.317，对应普通玩家平地直行的步速。其余五项填 0～120 的整数。 |
| 种族值 | 六项分别填写，HP 至少 1，其余允许 0，每项最高 255。这里的速度影响战斗。 |
| 基本信息 | 主副属性、特性、身高、体重、模型缩放、性别比例、捕获率、亲密度、经验、成长速度与蛋群等。副属性填 `""` 表示单属性。 |
| 击败后获得的努力值 | 分配击败 Huang_Plus 后获得的努力值。各项填 0～3。 |
| 可学习招式 | 按升级、招式学习器、教学、旧世代、遗传分组，支持宝可梦本体简体中文名或英文 ID。 |

例如，若要让她在 1 级就能学地震，找到「可学习招式」里的「升级」和「1」，在原数组末尾增加 `, "地震"`。也可以写 `, "earthquake"`。若想彻底移除一招，记得检查所有学习方式。修改招式表不会强制替换已有个体正在使用的四招。

重载遇到配置错误时，聊天栏会提示原因，原有设置继续生效。修正后重新执行指令即可。启动时配置解析失败会在 `logs/latest.log` 留下记录并使用内置数据。要重置，可先将配置改名保存，再启动生成新文件。

## 默认物种设定

内部 ID 为 `cobblemon:huangplus`，显示名为 Huang_Plus。图鉴编号暂定 2001，加入未知地区图鉴，随该图鉴汇入全国图鉴。属性为地面、钢，唯一特性为不挠之剑（`intrepidsword`）。

| HP | 攻击 | 防御 | 特攻 | 特防 | 速度 | 总和 |
|---:|---:|---:|---:|---:|---:|---:|
|125|150|110|0|110|125|620|

暂设为无性别、不能繁殖、无进化、无自然刷新。身高 2.4 米，体重 75 千克，捕获率 45，成长速度慢，击败后获得 3 点攻击努力值。

招式来自本地 Cobblemon 1.8.3 苍响和固拉多的完整物种招式表，保留所有原有等级和学习方式。苍响战斗形态中的巨兽斩另设为 33 级，与铁头同级。共 145 个不同招式，包含 29 条等级学习、112 条学习器、51 条教学、21 条旧世代记录。具体来源见 `招式表.csv`。旧世代等记录是否有可用获取途径取决于整合包。不会一次学会全部招式。

## 公主抱骑乘

地面骑乘的速度、加速、跳跃、转向和耐力默认均为 120。普通骑乘步速独立设置，未骑乘时的跟随行为保持不变。

1.4.2 给 Huang_Plus 的冲刺加速时间设置了 0.1 秒下限，等于本体加速 100 时的时间。这样可避免加速 120 时默认公式的分母接近零，引发异常位移和大量碰撞计算。其他物种和全局骑乘配置不变。

在平地选中队伍里的 Huang_Plus，按 `R` 放出。非战斗状态下，空手靠近并按住左 Shift 右键点击她，在交互菜单选「骑乘」。现有个体可以继续使用，无需鞍具。使用 WASD 移动、左 Ctrl 冲刺、空格跳跃。按 F5 切换视角，选中同一只后再按 R 下马。以上为畴锋当前键位。

普通和闪光形态均开放一个地面座位。她的模型比例由 0.95 调整至 1.19，约高 2.4 格，碰撞箱随本体缩放，建议走净高至少三格的通道。玩家保持原本大小和皮肤。右臂托背、左臂托腿，乘客跟随胸腔上的 `seat_1` 定位点，乘客横坐动作在 `huangplus_rider.animation.json`。

1.5.2 将公主抱时的 22° 头部侧倾限制在骑手本次渲染内。画完骑手就恢复头部和帽子外层，避免下车后或画其他玩家时仍然歪头。联机时需要更新各自的客户端并重启游戏，`/huangplus reload` 只重读物种配置。

运行 `python -B tools/carry_preview.py --video --size 640` 可离线预览。示范借用另一套皮肤扮演乘客，跳跃轨迹和镜头为演示值。加 `--shiny` 可交换皮肤。

## 动作与预览

用 Blockbench 5 打开 `build/Huang_Plus-1.4.0.bbmodel`，切到动画模式，选中动作后播放。工程包含她的骨架和定位点，乘客由游戏单独渲染。工程内嵌 128×64 材质图集，左半是原皮肤，右半是关节、剑鞘、剑和特效的纹理。默认姿势把未启用的武器和特效几何收在身体内部。编辑器里的锚点图标标记定位点，游戏里不会显示。

| 场景 | 动画 | 表现 |
|---|---|---|
| 平时站立、图鉴 | `ground_idle` | 抱胸呼吸，背后收剑 |
| 平时叫声、战斗叫声 | `cry`、`battle_cry` | 抬头展臂、持剑抬手，不重复触发出鞘声 |
| 移动 | `travel` | 交替迈步、抬膝和摆臂，循环 0.8 秒 |
| 公主抱 | `carry_idle`、`carry_walk`、`carry_run`、`carry_jump` | 托稳乘客，站立呼吸、走路、奔跑、腾空收腿 |
| 由站立或行走切换到战斗站姿 | `draw` | 伸手握住背后的剑柄，拔剑落到持剑位 |
| 战斗站立 | `battle_idle` | 屈膝持剑 |
| 剑舞 | `sword_dance` | 收剑再拔剑。直接以战斗姿势登场时也可用这招看拔剑 |
| 巨兽斩、圣剑、劈开及一般物理攻击 | `slash` | 转身蓄势、前冲斜斩、收势 |
| 地震、断崖之剑、重踏、跺脚等 | `slam` | 屈膝跳起，劈地扬起碎石 |
| 一般特殊招式和变化招式 | `charge` | 掌前的晶体聚拢，向前释放 |
| 受击、战败 | `recoil`、`faint` | 后仰、单膝跪地 |

行走和游泳暂时共用 `travel`。具体招式优先级由客户端招式效果决定，战斗动作只影响外观。若有指令权限，可尝试直接获取一只带四个演示招式的个体。

```mcfunction
/pokegive huangplus level=100 moves=swordsdance,behemothblade,moonblast,precipiceblades
```

## 修改和打包

在项目根目录运行 `python build.py`。使用 Python 3.12、JDK 21 和本地已运行过的「宝可梦：畴锋」实例离线编译通用配置和客户端入口，无需 Gradle。可通过环境变量 `JAVAC` 指定 javac 可执行文件，或用 `--instance` 指定另一套同版本的游戏实例。输出覆盖同名构建文件，不会写入客户端。物种默认值和完整招式表在 `src/data/cobblemon/species/custom/huangplus.json`。已有配置优先。CSV 为首版清单，手改 JSON 后不会自动更新。

### 读取正版玩家皮肤

普通形态使用从 Mojang 获取的 Huang_Plus 皮肤，闪光形态使用荒玥皮肤（`huangplus_shiny.png`）。两者共用细手臂分段模型和动作。运行 `python tools/preview.py --shiny --frame battle_idle 0` 可以预览闪光形态。游戏运行时不需要联网获取皮肤。换肤时需要 Pillow 来打包图集。账号换肤后可运行以下命令，在构建时重新读取普通形态的当前贴图及手臂款式。

```powershell
python build.py --player Huang_Plus
```

也可以将自己的 64×64 PNG 放到项目根目录，按皮肤款式任选一条执行。

```powershell
python build.py --skin Huang_Plus.png
python build.py --skin Huang_Plus.png --slim
```

本地 PNG 的第一条命令使用标准手臂，第二条使用细手臂。`--player` 和 `--skin` 仅作用于本次构建，省略后恢复源文件里的外观。重新构建后需把新 JAR 替换到游戏目录。

### 剑与战斗音效

普通和闪光形态共用八段无语音音效。点击己方 Huang_Plus 的可用招式时，客户端用较轻的随机挥剑声替换原按钮声。返回、换位、手动选目标以及其他物种沿用原声。这里使用 Fabric Loader 自带的 MixinExtras，仅替换本地播放声音的调用。

| 场景 | 音效 | 触发方式 |
|---|---|---|
| 上场 | 拔剑出鞘 | 开球并解除临时静音后等约 0.15 秒，三秒内不重复配战斗拔剑声 |
| 普通下场 | 收剑入鞘 | 收回第 5 刻开始，卡扣声靠近模型消失的时刻 |
| 战败 | 剑落地、跪地 | 战败标记、生命归零或 `faint` 动作，只播一次，优先于收剑 |
| 挥斩 | 轻剑、圣剑、重剑 | 三种各占 1/3，点招式和第 1.07 秒挥斩时分别随机，包含巨兽斩 |
| 剑舞 | 收剑后拔剑 | 第 0.50 秒入鞘，第 1.13 秒拔剑 |
| 跳砸 | 劈地碎石 | 第 0.96 秒开始，约 1.20 秒落地 |
| 蓄力 | 聚能释放 | 第 0.45 秒开始，约 1.20 秒爆发 |

资源位于 `src/assets/cobblemon/sounds/pokemon/huangplus/`，采用 48 kHz 单声道 OGG Vorbis。待机环境声为空轨，避免循环响剑。若需从 `build/sfx-preview/` 的八段 WAV 重新编码，可运行 `python tools/encode_sfx.py`，再运行 `python build.py`。仅重新打包时无需转码。历史录音脚本只向 `build/legacy-voices/` 导出，不再覆盖游戏资源。

### 在 Blockbench 中调整

保留原有骨骼名称和动画名，分别导出 Bedrock 几何与动画到 `src/assets/cobblemon/bedrock/pokemon/` 下的 `models/2001_huangplus/huangplus.geo.json` 与 `animations/2001_huangplus/huangplus.animation.json`。贴图放在 `src/assets/cobblemon/textures/pokemon/2001_huangplus/huangplus_atlas.png`。动作绑定在 `posers/2001_huangplus/huangplus.json`。运行 `python build.py` 打包导出的文件。保留原物种 ID 可以继续使用已有个体。

### 用脚本重新生成

文件 `rig.py` 定义关节与几何，`arsenal.py` 打包图集，`choreography.py` 定义关键帧与触发关系。以下命令会覆盖对应生成文件，若已手动编辑，请先另存修改。

```powershell
python choreography.py
python tools/blockbench.py
python tools/preview.py
python build.py
```

重新生成图集需要 Pillow。离线预览另需 NumPy 和 FFmpeg 或 imageio-ffmpeg。直接运行最后一条命令可使用现有素材打包，无需重做动作。
