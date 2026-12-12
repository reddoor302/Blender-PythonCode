# -*- coding: utf-8 -*-
"""
什器搬入出スタッフの仕事の流れ（Blender Pythonスクリプト）

入力: input/text（地下鉄 谷町九丁目駅/百貨店での什器搬入出スタッフの求人）
内容: 17:50現地集合 → 什器の搬入 → 設置補助 → 搬出 → 21:00終了 → まとめ
使い方: BlenderのScriptingワークスペースで開いてRun Script。
        Ctrl+F12でPNG連番を furniture_carry_frames/ に出力。
"""
import bpy
import math
import os

FPS = 24
FRAME_END = 960  # 約40秒


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()
    for block in (bpy.data.meshes, bpy.data.curves, bpy.data.materials,
                  bpy.data.cameras, bpy.data.lights):
        for item in list(block):
            block.remove(item)


def srgb(c):
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
                 for v in c) + (1.0,)


def mat(name, color, roughness=0.8):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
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


def empty(name, loc=(0, 0, 0)):
    obj = bpy.data.objects.new(name, None)
    obj.location = loc
    bpy.context.collection.objects.link(obj)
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


def text_obj(name, body, loc, size, material, align="CENTER"):
    curve = bpy.data.curves.new(name, "FONT")
    curve.body = body
    curve.size = size
    curve.align_x = align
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
    obj.hide_render = hide
    obj.hide_viewport = hide
    obj.keyframe_insert(data_path="hide_render", frame=frame)
    obj.keyframe_insert(data_path="hide_viewport", frame=frame)
    for child in obj.children_recursive:
        child.hide_render = hide
        child.hide_viewport = hide
        child.keyframe_insert(data_path="hide_render", frame=frame)
        child.keyframe_insert(data_path="hide_viewport", frame=frame)


def person(name, loc, shirt, pants):
    root = empty(name, loc)
    skin = mat(name + "_skin", (0.95, 0.76, 0.60))
    shirt_m = mat(name + "_shirt", shirt)
    pants_m = mat(name + "_pants", pants)
    cap_m = mat(name + "_cap", (0.15, 0.25, 0.55))
    sphere("Head", (0, 0, 1.62), 0.21, skin, root)
    cylinder("Cap", (0, 0, 1.78), 0.22, 0.10, cap_m, root)
    cylinder("Body", (0, 0, 1.05), 0.26, 0.75, shirt_m, root)
    for side in (-1, 1):
        cylinder("Arm", (0.36 * side, 0, 1.05), 0.09, 0.65, shirt_m, root,
                 rot=(0, math.radians(18 * side), 0))
        cylinder("Leg", (0.14 * side, 0, 0.36), 0.11, 0.72, pants_m, root)
        box("Shoe", (0.14 * side, -0.05, 0.04), (0.16, 0.30, 0.08),
            mat(name + "_shoe", (0.12, 0.12, 0.14)), root)
    return root


def shelf(name, loc, material):
    """什器（棚）を表す簡易モデル。"""
    root = empty(name, loc)
    for x in (-0.55, 0.55):
        box("Post", (x, 0, 0.9), (0.08, 0.5, 1.8), material, root)
    for z in (0.25, 0.85, 1.45):
        box("Board", (0, 0, z), (1.2, 0.55, 0.06), material, root)
    return root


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
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = srgb((0.75, 0.85, 0.95))
    bg.inputs[1].default_value = 0.5
    # レンダリング出力先
    base = os.path.dirname(os.path.abspath(__file__)) \
        if "__file__" in globals() else os.path.expanduser("~")
    scene.render.filepath = os.path.join(base, "furniture_carry_frames", "frame_")
    scene.render.image_settings.file_format = "PNG"

    # カメラとライト
    bpy.ops.object.camera_add(location=(0, -15, 7.5),
                              rotation=(math.radians(68), 0, 0))
    scene.camera = bpy.context.object
    scene.camera.data.lens = 42
    bpy.ops.object.light_add(type="SUN", location=(6, -6, 12),
                             rotation=(math.radians(50), 0, math.radians(35)))
    bpy.context.object.data.energy = 2.2
    bpy.ops.object.light_add(type="AREA", location=(0, -8, 9),
                             rotation=(math.radians(60), 0, 0))
    bpy.context.object.data.energy = 250
    bpy.context.object.data.size = 10


def build():
    setup()
    floor_m = mat("floor", (0.82, 0.84, 0.86))
    wall_m = mat("wall", (0.92, 0.90, 0.85))
    store_m = mat("store", (0.85, 0.70, 0.55))
    shelf_m = mat("shelf", (0.55, 0.62, 0.70), roughness=0.4)
    truck_m = mat("truck", (0.95, 0.95, 0.97))
    dark_m = mat("dark", (0.15, 0.16, 0.18))
    white_m = mat("white", (1, 1, 1))
    caption_m = mat("caption_board", (0.10, 0.12, 0.20))

    box("Floor", (0, 1, -0.05), (24, 16, 0.1), floor_m)
    box("BackWall", (0, 6.5, 3), (24, 0.3, 6), wall_m)
    # 百貨店の入口
    box("Store", (4.5, 5.2, 2.2), (7, 1.2, 4.4), store_m)
    text_obj("StoreLabel", "百貨店", (4.5, 4.5, 3.6), 0.7, white_m)
    # 納品場のトラック
    truck = empty("Truck", (-6.5, 3.5, 0))
    box("TruckBody", (0, 0, 1.5), (4.2, 1.9, 2.2), truck_m, truck)
    box("TruckCab", (2.6, 0, 1.0), (1.2, 1.8, 1.4), shelf_m, truck)
    for x in (-1.4, 1.4, 2.6):
        for y in (-0.95, 0.95):
            cylinder("Wheel", (x, y, 0.4), 0.4, 0.25, dark_m, truck,
                     rot=(math.radians(90), 0, 0))
    text_obj("TruckLabel", "納品場", (-6.5, 2.4, 3.2), 0.55, white_m)

    # 作業員2名（2名募集）
    worker1 = person("Worker1", (-4.5, -1.5, 0), (0.20, 0.45, 0.85),
                     (0.25, 0.28, 0.35))
    worker2 = person("Worker2", (-3.2, -1.5, 0), (0.85, 0.45, 0.20),
                     (0.25, 0.28, 0.35))
    leader = person("Leader", (2.5, 0.5, 0), (0.25, 0.65, 0.35),
                    (0.25, 0.28, 0.35))

    # 什器2台
    shelf1 = shelf("Shelf1", (-5.2, 1.6, 0), shelf_m)
    shelf2 = shelf("Shelf2", (-3.8, 1.6, 0), shelf_m)

    # 字幕バー（画面下部）
    box("CaptionBoard", (0, -6.2, 0.85), (15.5, 0.18, 1.5), caption_m)
    captions = [
        (1, 150, "17:50 現地集合（谷町九丁目駅から徒歩3分）"),
        (151, 330, "18:00 作業開始：什器を搬入します"),
        (331, 540, "什器の設置補助：対人・対物に注意して運搬"),
        (541, 750, "什器の搬出：防火扉に接触しないよう注意"),
        (751, 870, "21:00 作業終了・完了報告"),
        (871, 960, "まとめ：18:00〜21:00 実働3時間、給料3,195円"),
    ]
    for start, end, body in captions:
        cap = text_obj("Caption", body, (0, -6.45, 0.9), 0.62, white_m)
        key_hide(cap, 1, True)
        key_hide(cap, start, False)
        key_hide(cap, end + 1, True)

    # 集合：作業員がリーダーの前へ
    key_loc(worker1, 1, (-4.5, -1.5, 0))
    key_loc(worker1, 130, (1.2, -0.8, 0))
    key_loc(worker2, 1, (-3.2, -1.5, 0))
    key_loc(worker2, 130, (2.2, -0.9, 0))
    # 搬入：トラック側へ移動し、什器を百貨店側へ運ぶ
    key_loc(worker1, 200, (-5.9, 0.8, 0))
    key_loc(worker2, 200, (-4.5, 0.8, 0))
    key_loc(shelf1, 200, (-5.2, 1.6, 0))
    key_loc(shelf1, 330, (3.2, 3.4, 0))
    key_loc(worker1, 330, (2.5, 2.6, 0))
    key_loc(shelf2, 260, (-3.8, 1.6, 0))
    key_loc(shelf2, 390, (5.6, 3.4, 0))
    key_loc(worker2, 390, (4.9, 2.6, 0))
    # 設置補助：位置を整える
    key_loc(shelf1, 470, (3.2, 3.4, 0))
    key_loc(shelf1, 540, (3.0, 3.8, 0))
    key_loc(shelf2, 540, (5.8, 3.8, 0))
    key_rot(worker1, 400, (math.radians(18), 0, 0))
    key_rot(worker1, 540, (0, 0, 0))
    key_rot(worker2, 400, (math.radians(18), 0, 0))
    key_rot(worker2, 540, (0, 0, 0))
    # 搬出：什器をトラック側へ戻す
    key_loc(shelf1, 560, (3.0, 3.8, 0))
    key_loc(shelf1, 700, (-5.2, 1.6, 0))
    key_loc(worker1, 700, (-5.9, 0.8, 0))
    key_loc(shelf2, 620, (5.8, 3.8, 0))
    key_loc(shelf2, 750, (-3.8, 1.6, 0))
    key_loc(worker2, 750, (-4.5, 0.8, 0))
    # 終了：リーダーの前へ戻る
    key_loc(worker1, 830, (1.2, -0.8, 0))
    key_loc(worker2, 830, (2.2, -0.9, 0))
    key_loc(worker1, 960, (1.2, -0.8, 0))
    key_loc(worker2, 960, (2.2, -0.9, 0))

    # まとめボード
    board = box("SummaryBoard", (0, 5.6, 3.4), (11, 0.2, 3.4), caption_m)
    summary = text_obj(
        "Summary",
        "什器搬入出スタッフ\n18:00〜21:00（実働3時間）\n"
        "給料 3,195円／日\n持ち物：ラバー軍手・カッター・マスク",
        (0, 5.35, 3.4), 0.55, white_m)
    key_hide(board, 1, True)
    key_hide(board, 871, False)
    key_hide(summary, 1, True)
    key_hide(summary, 871, False)


if __name__ == "__main__":
    build()
    print("什器搬入出スタッフのシーンを作成しました（{}フレーム）".format(FRAME_END))
