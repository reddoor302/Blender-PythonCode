# -*- coding: utf-8 -*-
"""
什器搬入出スタッフの仕事の流れ（詳細版）

入力: input/text（地下鉄 谷町九丁目駅/百貨店での什器搬入出スタッフ）
流れ: 17:50現地集合 → 点呼・持ち物確認 → 18:00搬入 → 設置補助
      → 搬出 → 21:00終了・完了報告 → まとめ
約60秒 / 1440フレーム / 1920x1080 / 24FPS

使い方: BlenderのScriptingワークスペースで開いてRun Script。
        Ctrl+F12でMP4動画 furniture_carry.mp4 を出力
        （EXPORT_MP4=FalseにするとPNG連番出力）。
注意: ノードは名前ではなくタイプで検索するため、Blenderの表示言語が
      日本語でも英語でも動作します。
"""
import bpy
import math
import os

FPS = 24
FRAME_END = 1440
EXPORT_MP4 = True  # FalseでPNG連番出力


# ---------------------------------------------------------------- 基本部品
def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()
    for block in (bpy.data.meshes, bpy.data.curves, bpy.data.materials,
                  bpy.data.cameras, bpy.data.lights, bpy.data.worlds):
        for item in list(block):
            block.remove(item)


def srgb(c):
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
                 for v in c) + (1.0,)


def mat(name, color, roughness=0.8):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = srgb(color)
    bsdf.inputs["Roughness"].default_value = roughness
    return m


def box(name, loc, scale, material, parent=None):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if material:
        obj.data.materials.append(material)
    if parent:
        obj.parent = parent
    return obj


def sphere(name, loc, radius, material, parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=radius, location=loc)
    obj = bpy.context.object
    obj.name = name
    if material:
        obj.data.materials.append(material)
    if parent:
        obj.parent = parent
    return obj


def cylinder(name, loc, radius, depth, material, parent=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=depth,
                                        location=loc, rotation=rot)
    obj = bpy.context.object
    obj.name = name
    if material:
        obj.data.materials.append(material)
    if parent:
        obj.parent = parent
    return obj


def empty(name, loc=(0, 0, 0), parent=None):
    obj = bpy.data.objects.new(name, None)
    obj.location = loc
    bpy.context.collection.objects.link(obj)
    if parent:
        obj.parent = parent
    return obj


def find_font():
    candidates = [
        "C:/Windows/Fonts/YuGothM.ttc", "C:/Windows/Fonts/meiryo.ttc",
        "C:/Windows/Fonts/msgothic.ttc",
        "/System/Library/Fonts/Hiragino Sans GB.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    ]
    for path in candidates:
        if os.path.exists(path):
            return bpy.data.fonts.load(path)
    return None


FONT = None


def text_obj(name, body, loc, size, material):
    curve = bpy.data.curves.new(name, "FONT")
    curve.body = body
    curve.size = size
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    if FONT:
        curve.font = FONT
    obj = bpy.data.objects.new(name, curve)
    obj.location = loc
    obj.rotation_euler = (math.radians(90), 0, 0)
    bpy.context.collection.objects.link(obj)
    if material:
        curve.materials.append(material)
    return obj


def key_loc(obj, frame, loc):
    obj.location = loc
    obj.keyframe_insert(data_path="location", frame=frame)


def key_rot(obj, frame, rot):
    obj.rotation_euler = rot
    obj.keyframe_insert(data_path="rotation_euler", frame=frame)


def key_hide(obj, frame, hide):
    for target in [obj] + list(obj.children_recursive):
        target.hide_render = hide
        target.hide_viewport = hide
        target.keyframe_insert(data_path="hide_render", frame=frame)
        target.keyframe_insert(data_path="hide_viewport", frame=frame)


# ---------------------------------------------------------------- 人物
def person(name, loc, shirt, pants, cap_color=(0.15, 0.25, 0.55)):
    """関節（肩・股・腰）を持つ簡易人物。歩行・運搬ポーズが付けられる。"""
    root = empty(name, loc)
    skin = mat(name + "_skin", (0.95, 0.76, 0.60))
    shirt_m = mat(name + "_shirt", shirt)
    pants_m = mat(name + "_pants", pants)
    cap_m = mat(name + "_cap", cap_color)
    shoe_m = mat(name + "_shoe", (0.12, 0.12, 0.14))
    mask_m = mat(name + "_mask", (0.95, 0.97, 1.0))

    hips = empty(name + "_hips", (0, 0, 0.95), root)
    torso = empty(name + "_torso", (0, 0, 0), hips)
    cylinder("Body", (0, 0, 0.28), 0.26, 0.62, shirt_m, torso)
    sphere("Head", (0, 0, 0.82), 0.21, skin, torso)
    cylinder("Cap", (0, 0, 0.97), 0.22, 0.10, cap_m, torso)
    box("Mask", (0, -0.19, 0.78), (0.26, 0.06, 0.16), mask_m, torso)

    parts = {"root": root, "hips": hips, "torso": torso}
    for side, label in ((-1, "L"), (1, "R")):
        shoulder = empty(name + "_shoulder" + label, (0.34 * side, 0, 0.48),
                         torso)
        cylinder("Arm" + label, (0, 0, -0.30), 0.085, 0.60, shirt_m, shoulder)
        sphere("Hand" + label, (0, 0, -0.62), 0.09,
               mat(name + "_glove", (0.85, 0.75, 0.55)), shoulder)
        parts["arm" + label] = shoulder
        hip = empty(name + "_hip" + label, (0.14 * side, 0, 0), hips)
        cylinder("Leg" + label, (0, 0, -0.38), 0.11, 0.76, pants_m, hip)
        box("Shoe" + label, (0, -0.05, -0.90), (0.16, 0.30, 0.09), shoe_m, hip)
        parts["leg" + label] = hip
    return parts


def pose(parts, frame, arm_x=0.0, leg_x=0.0, bend=0.0, bob=0.0):
    key_rot(parts["armL"], frame, (arm_x, 0, math.radians(-6)))
    key_rot(parts["armR"], frame, (-arm_x if leg_x else arm_x, 0,
                                   math.radians(6)))
    key_rot(parts["legL"], frame, (leg_x, 0, 0))
    key_rot(parts["legR"], frame, (-leg_x, 0, 0))
    key_rot(parts["torso"], frame, (bend, 0, 0))
    key_loc(parts["hips"], frame, (0, 0, 0.95 + bob))


def walk(parts, f1, f2, start, end, carry=False, face=None):
    """start→endへ歩く。carry=Trueで両腕を前に出して運ぶ姿勢。"""
    root = parts["root"]
    key_loc(root, f1, start)
    key_loc(root, f2, end)
    dx, dy = end[0] - start[0], end[1] - start[1]
    if face is None and (dx or dy):
        face = math.atan2(dx, -dy)
    if face is not None:
        key_rot(root, f1, (0, 0, face))
        key_rot(root, f2, (0, 0, face))
    steps = max(2, int((f2 - f1) / 12))
    for i in range(steps + 1):
        f = f1 + (f2 - f1) * i // steps
        swing = math.radians(28) * (1 if i % 2 == 0 else -1)
        if i in (0, steps):
            swing = 0.0
        if carry:
            pose(parts, f, arm_x=math.radians(-72), leg_x=swing,
                 bend=math.radians(8),
                 bob=0.03 if i % 2 else 0.0)
        else:
            pose(parts, f, arm_x=swing, leg_x=swing,
                 bob=0.03 if i % 2 else 0.0)


def stand(parts, frame, arm_x=0.0, bend=0.0):
    pose(parts, frame, arm_x=arm_x, bend=bend)


# ---------------------------------------------------------------- 什器・小物
def shelf(name, loc, material, goods_m):
    root = empty(name, loc)
    for x in (-0.6, 0.6):
        for y in (-0.28, 0.28):
            box("Post", (x, y, 0.95), (0.07, 0.07, 1.9), material, root)
    for z in (0.2, 0.8, 1.4, 1.88):
        box("Board", (0, 0, z), (1.3, 0.65, 0.05), material, root)
    for i, x in enumerate((-0.4, 0.0, 0.4)):
        box("Goods", (x, 0, 1.02), (0.3, 0.4, 0.38), goods_m, root)
        box("Goods2", (x, 0, 0.42), (0.3, 0.4, 0.38), goods_m, root)
    return root


def cone(name, loc, material):
    bpy.ops.mesh.primitive_cone_add(radius1=0.22, radius2=0.05, depth=0.55,
                                    location=(loc[0], loc[1], 0.28))
    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(material)
    return obj


# ---------------------------------------------------------------- シーン
def setup():
    global FONT
    clear_scene()
    FONT = find_font()
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = FRAME_END
    scene.render.fps = FPS
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    for engine in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "BLENDER_WORKBENCH"):
        try:
            scene.render.engine = engine
            break
        except Exception:
            pass
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    world = bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    # ノード名は表示言語で変わるため、タイプで検索する
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = srgb((0.72, 0.82, 0.94))
    bg.inputs[1].default_value = 0.5
    base = os.path.dirname(os.path.abspath(__file__)) \
        if "__file__" in globals() else os.path.expanduser("~")
    if EXPORT_MP4:
        # Blender内蔵FFmpegでMP4（H.264）を直接出力
        scene.render.filepath = os.path.join(base, "furniture_carry.mp4")
        scene.render.image_settings.file_format = "FFMPEG"
        scene.render.ffmpeg.format = "MPEG4"
        scene.render.ffmpeg.codec = "H264"
        scene.render.ffmpeg.constant_rate_factor = "MEDIUM"
        scene.render.ffmpeg.ffmpeg_preset = "GOOD"
        scene.render.ffmpeg.gopsize = FPS * 2
    else:
        scene.render.filepath = os.path.join(base, "furniture_carry_frames",
                                             "frame_")
        scene.render.image_settings.file_format = "PNG"

    bpy.ops.object.camera_add(location=(0, -19, 9.5),
                              rotation=(math.radians(64), 0, 0))
    scene.camera = bpy.context.object
    scene.camera.data.lens = 38
    bpy.ops.object.light_add(type="SUN", location=(6, -6, 12),
                             rotation=(math.radians(50), 0, math.radians(35)))
    bpy.context.object.data.energy = 2.2
    bpy.ops.object.light_add(type="AREA", location=(0, -8, 9),
                             rotation=(math.radians(60), 0, 0))
    bpy.context.object.data.energy = 250
    bpy.context.object.data.size = 10


def build():
    setup()
    floor_m = mat("floor", (0.80, 0.82, 0.84))
    road_m = mat("road", (0.45, 0.46, 0.48))
    wall_m = mat("wall", (0.92, 0.90, 0.85))
    store_m = mat("store", (0.88, 0.72, 0.55))
    glass_m = mat("glass", (0.55, 0.75, 0.85), roughness=0.2)
    shelf_m = mat("shelf", (0.55, 0.62, 0.70), roughness=0.4)
    goods_m = mat("goods", (0.85, 0.60, 0.35))
    truck_m = mat("truck", (0.95, 0.95, 0.97))
    dark_m = mat("dark", (0.15, 0.16, 0.18))
    white_m = mat("white", (1, 1, 1))
    red_m = mat("red", (0.85, 0.25, 0.20))
    caption_m = mat("caption_board", (0.10, 0.12, 0.20))

    # 地面・道路・壁
    box("Floor", (0, 1, -0.05), (26, 17, 0.1), floor_m)
    box("Road", (-6.5, 2.2, 0.01), (8, 3.4, 0.04), road_m)
    box("BackWall", (0, 7, 3.2), (26, 0.3, 6.4), wall_m)

    # 駅の入口（左）
    box("Station", (-9.5, 5.6, 1.6), (3.6, 1.0, 3.2),
        mat("station", (0.35, 0.45, 0.65)))
    text_obj("StationLabel", "谷町九丁目駅", (-9.5, 5.0, 2.6), 0.5, white_m)

    # 百貨店（右）
    box("Store", (5.5, 5.8, 2.6), (8.5, 1.4, 5.2), store_m)
    box("StoreGlass", (5.5, 5.05, 1.5), (7.5, 0.15, 2.6), glass_m)
    box("StoreDoor", (3.2, 5.0, 1.1), (1.6, 0.18, 2.2), dark_m)
    text_obj("StoreLabel", "百貨店", (5.5, 5.0, 4.3), 0.8, white_m)
    text_obj("FireDoorLabel", "防火扉", (1.8, 4.85, 2.6), 0.38, white_m)
    box("FireDoor", (1.8, 5.05, 1.1), (1.1, 0.15, 2.2), red_m)

    # 納品場のトラック
    truck = empty("Truck", (-6.0, 3.6, 0))
    box("TruckBody", (0, 0, 1.6), (4.4, 2.0, 2.4), truck_m, truck)
    box("TruckCab", (2.8, 0, 1.05), (1.3, 1.9, 1.5), shelf_m, truck)
    box("TruckWindow", (3.2, 0, 1.45), (0.6, 1.7, 0.6), glass_m, truck)
    for x in (-1.5, 1.5, 2.8):
        for y in (-1.0, 1.0):
            cylinder("Wheel", (x, y, 0.42), 0.42, 0.28, dark_m, truck,
                     rot=(math.radians(90), 0, 0))
    text_obj("TruckLabel", "上本町近鉄納品場", (-6.0, 2.45, 3.3), 0.5, white_m)
    for x in (-9.5, -2.5):
        cone("Cone", (x, 0.6, 0), red_m)

    # 人物：作業員2名＋リーダー
    w1 = person("Worker1", (-9.0, 3.2, 0), (0.20, 0.45, 0.85),
                (0.25, 0.28, 0.35))
    w2 = person("Worker2", (-8.2, 3.2, 0), (0.85, 0.45, 0.20),
                (0.25, 0.28, 0.35))
    leader = person("Leader", (0.5, 0.8, 0), (0.25, 0.65, 0.35),
                    (0.25, 0.28, 0.35), cap_color=(0.85, 0.30, 0.20))
    stand(leader, 1)

    # 什器2台（トラック横に待機）
    shelf1 = shelf("Shelf1", (-5.6, 1.2, 0), shelf_m, goods_m)
    shelf2 = shelf("Shelf2", (-3.9, 1.2, 0), shelf_m, goods_m)

    # 字幕バー
    box("CaptionBoard", (0, -7.0, 0.42), (15, 0.18, 0.85), caption_m)
    captions = [
        (1, 180, "17:50 現地集合（谷町九丁目駅から徒歩3分）"),
        (181, 360, "点呼・持ち物確認（ラバー軍手・カッター・マスク）"),
        (361, 660, "18:00 作業開始：什器を百貨店へ搬入"),
        (661, 900, "設置補助：位置を合わせる（対人・対物に注意）"),
        (901, 1140, "什器の搬出：防火扉に接触しないよう注意"),
        (1141, 1290, "21:00 作業終了・完了報告"),
        (1291, 1440, "まとめ：実働3時間、給料3,195円"),
    ]
    for start, end, body in captions:
        cap = text_obj("Caption", body, (0, -7.25, 0.46), 0.5, white_m)
        key_hide(cap, 1, True)
        key_hide(cap, start, False)
        if end < FRAME_END:
            key_hide(cap, end + 1, True)

    # 1) 集合：駅からリーダーの前へ歩く
    walk(w1, 1, 150, (-9.0, 3.2, 0), (-0.6, -0.4, 0))
    walk(w2, 20, 170, (-8.2, 3.2, 0), (0.6, -0.5, 0))
    stand(w1, 180)
    stand(w2, 180)
    # リーダーが説明（腕を上げる）
    pose(leader, 200, arm_x=math.radians(-50))
    pose(leader, 260, arm_x=math.radians(-20))
    pose(leader, 320, arm_x=math.radians(-50))
    stand(leader, 360)

    # 2) 搬入：2人で什器1を運ぶ
    walk(w1, 361, 430, (-0.6, -0.4, 0), (-6.4, 1.2, 0))
    walk(w2, 361, 430, (0.6, -0.5, 0), (-4.8, 1.2, 0))
    key_loc(shelf1, 430, (-5.6, 1.2, 0))
    key_loc(shelf1, 630, (3.2, 3.6, 0))
    walk(w1, 431, 630, (-6.4, 1.2, 0), (2.4, 3.6, 0), carry=True)
    walk(w2, 431, 630, (-4.8, 1.2, 0), (4.0, 3.6, 0), carry=True)

    # 3) 設置補助：什器1の位置調整＋什器2も運んで並べる
    stand(w1, 660, arm_x=math.radians(-60), bend=math.radians(12))
    stand(w2, 660, arm_x=math.radians(-60), bend=math.radians(12))
    key_loc(shelf1, 660, (3.2, 3.6, 0))
    key_loc(shelf1, 720, (3.0, 4.0, 0))
    walk(w1, 730, 800, (2.4, 3.6, 0), (-4.7, 1.2, 0))
    walk(w2, 730, 800, (4.0, 3.6, 0), (-3.1, 1.2, 0))
    key_loc(shelf2, 800, (-3.9, 1.2, 0))
    key_loc(shelf2, 900, (5.6, 4.0, 0))
    walk(w1, 801, 900, (-4.7, 1.2, 0), (4.8, 4.0, 0), carry=True)
    walk(w2, 801, 900, (-3.1, 1.2, 0), (6.4, 4.0, 0), carry=True)

    # 4) 搬出：什器2→什器1の順にトラック側へ戻す
    key_loc(shelf2, 920, (5.6, 4.0, 0))
    key_loc(shelf2, 1040, (-3.9, 1.2, 0))
    walk(w1, 921, 1040, (4.8, 4.0, 0), (-4.7, 1.2, 0), carry=True)
    walk(w2, 921, 1040, (6.4, 4.0, 0), (-3.1, 1.2, 0), carry=True)
    walk(w1, 1050, 1080, (-4.7, 1.2, 0), (2.2, 4.0, 0))
    walk(w2, 1050, 1080, (-3.1, 1.2, 0), (3.8, 4.0, 0))
    key_loc(shelf1, 1080, (3.0, 4.0, 0))
    key_loc(shelf1, 1140, (-5.6, 1.2, 0))
    walk(w1, 1081, 1140, (2.2, 4.0, 0), (-6.4, 1.2, 0), carry=True)
    walk(w2, 1081, 1140, (3.8, 4.0, 0), (-4.8, 1.2, 0), carry=True)

    # 5) 終了報告：リーダーの前へ
    walk(w1, 1150, 1230, (-6.4, 1.2, 0), (-0.6, -0.4, 0))
    walk(w2, 1150, 1230, (-4.8, 1.2, 0), (0.6, -0.5, 0))
    stand(w1, 1260)
    stand(w2, 1260)
    pose(leader, 1260, arm_x=math.radians(-40))
    stand(leader, 1290)

    # まとめボード
    board = box("SummaryBoard", (-1.5, 5.9, 3.6), (11.5, 0.2, 3.6), caption_m)
    summary = text_obj(
        "Summary",
        "什器搬入出スタッフ\n18:00〜21:00（実働3時間・休憩なし）\n"
        "給料 3,195円／日\n服装：長袖・長ズボン（派手でない服）\n"
        "持ち物：ラバー軍手・カッター・不織布マスク",
        (-1.5, 5.65, 3.35), 0.5, white_m)
    key_hide(board, 1, True)
    key_hide(board, 1291, False)
    key_hide(summary, 1, True)
    key_hide(summary, 1291, False)


if __name__ == "__main__":
    build()
    print("什器搬入出スタッフ（詳細版）のシーンを作成しました"
          "（{}フレーム）".format(FRAME_END))
