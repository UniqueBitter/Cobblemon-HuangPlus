"""为 Huang_Plus 的分段肢体、武器和特效打包 Bedrock 方块 UV。"""

from io import BytesIO

from PIL import Image


def make_atlas(skin: bytes, slim: bool) -> bytes:
    with Image.open(BytesIO(skin)) as source:
        if source.size != (64, 64):
            raise ValueError("玩家皮肤应为 64×64")
        player = source.convert("RGBA")
    atlas = Image.new("RGBA", (128, 64))
    atlas.paste(player, (0, 0))

    def limb(src, x, y, width, height):
        # 玩家四肢深度固定为 4，保留原来的底面，切口用紧邻的侧面像素封顶。
        u, v = src
        side = v + 16 - height
        atlas.paste(player.crop((u, side, u + 2 * (width + 4), v + 16)), (x, y + 4))
        bottom = u + 4 + width
        atlas.paste(player.crop((bottom, v, bottom + width, v + 4)), (x + 4 + width, y))
        edge = player.crop((u + 4, side, u + 4 + width, side + 1))
        atlas.paste(edge.resize((width, 4), Image.Resampling.NEAREST), (x + 4, y))

    arms = [(40, 16), (40, 32), (32, 48), (48, 48)]
    legs = [(0, 16), (0, 32), (16, 48), (0, 48)]
    for i, (arm, leg) in enumerate(zip(arms, legs)):
        limb(arm, 64 + 16 * i, 0, 3 if slim else 4, 5)
        limb(leg, 64 + 16 * i, 10, 4, 6)

    jade, ivory, rock, gold = "#45f5cf", "#fff4cd", "#2a2939", "#ffbf51"
    palette = {
        "J": jade, "I": ivory, "R": rock, "G": gold, "W": "#f3ffff",
        "A": "#aff9f4", "B": "#82c4d2", "T": "#11ac9f", "D": "#116967",
        "O": "#b16b2f", "C": "#663e28", "N": "#101724", "S": "#38445b",
    }

    def box(x, y, w, d, top, bottom, rows):
        # 顶、底位于第一排。其下从左至右为窄边、正面、窄边、背面。
        atlas.paste(palette[top], (x + d, y, x + d + w, y + d))
        atlas.paste(palette[bottom], (x + d + w, y, x + d + 2 * w, y + d))
        for j, (edge, face) in enumerate(rows, y + d):
            for i, key in enumerate(edge + face + edge[::-1] + face[::-1], x):
                atlas.putpixel((i, j), (*bytes.fromhex(palette[key][1:]), 255))

    blade = [("W", "W" + c + "A") for c in "AJJTTJTTJTTDDD"]
    blade[-2:] = [("B", "AJB"), ("O", "IGG")]
    box(64, 20, 3, 1, "W", "G", blade)
    box(74, 20, 1, 1, "W", "J", [("W", "W"), ("A", "A")])
    box(80, 20, 7, 2, "I", "O", [("GO", "IGTJTGI")])
    box(80, 24, 1, 1, "G", "G", [("C", c) for c in "GRDRDG"])
    box(86, 24, 2, 2, "G", "O", [("GT", "IJ"), ("OG", "TG")])
    sheath = [
        ("GO", "IGGI"), ("OC", "OGGO"), ("RN", "GSSG"), ("RN", "RJTR"),
        ("RN", "DTJD"), ("RN", "RSTG"), ("RN", "GTSR"), ("RN", "RSNR"),
        ("RN", "RSNR"), ("RN", "GNSR"), ("RN", "RSTG"), ("RN", "DJTD"),
        ("RN", "RTJR"), ("OC", "OGGO"), ("GO", "IGGI"), ("OC", "OGGO"),
    ]
    box(98, 20, 4, 2, "N", "G", sheath)
    box(112, 20, 5, 3, "O", "C", [("IGO", "IGJGI"), ("OCO", "OGTGO")])
    for x, color in zip(range(64, 128, 16), (jade, ivory, rock, gold)):
        atlas.paste(color, (x, 40, x + 16, 56))
    out = BytesIO()
    atlas.save(out, "PNG")
    return out.getvalue()
