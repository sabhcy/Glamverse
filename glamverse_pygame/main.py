import copy
import math
import os
import random
import time
import pygame

from audio import GlamPygameAudio
from data import (
    BLUSH_SWATCHES,
    COUTURE_COLORS,
    DEFAULT_LOOK,
    EYE_COLORS,
    FASHION_CHALLENGES,
    GEM_PRESETS,
    HAIR_COLORS,
    LIP_SWATCHES,
    SHADOW_SWATCHES,
    SKIN_TONES,
    UI_BLUSH,
    UI_BORDER,
    UI_GOLD,
    UI_GOLD_LIGHT,
    UI_INK,
    UI_LAVENDER,
    UI_MUTED,
    UI_PEARL,
    UI_WHITE,
    evaluate_look_for_challenge,
    load_progress,
    make_saved_look,
    save_progress,
)
from renderer import blit_model_fitted, draw_gradient_rect, render_model_surface
from ui import ColorPickerModal, InspectorBuilder, UIContext, draw_button

STUDIO_TABS = [
    ("fashion", "Fashion"),
    ("jewellery", "Jewellery"),
    ("makeup", "Makeup"),
    ("hair", "Hairstyle"),
    ("hair_accessories", "Hair Accs"),
    ("model", "Model"),
]

EXPORT_DIR = os.path.join(os.path.dirname(__file__), "glamverse_exports")


class GlamVerseApp:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("GlamVerse — Imagine it. Design it. Wear it.")
        self.screen = pygame.display.set_mode((1320, 820), pygame.RESIZABLE)
        self.clock = pygame.time.Clock()
        self.ui = UIContext()
        self.audio = GlamPygameAudio()

        self.progress = load_progress()
        self.look = copy.deepcopy(self.progress.get("activeDraft", DEFAULT_LOOK))
        self.history = []
        self.future = []

        self.mode = "WELCOME"  # WELCOME | STUDIO | CHALLENGES | COLLECTION | RUNWAY | PHOTO_STUDIO
        self.studio_tab = "fashion"
        self.zoom_face = False
        self.active_challenge = None
        self.editing_look_id = None
        self.editing_look_name = None

        self.selected_dec_id = None
        self.selected_ha_id = None
        self.active_makeup_target = "lipstick"
        self.inspector_scroll = 0
        self.inspector_max_scroll = 0
        self.list_scroll = 0

        # Interaction state
        self.dragging_slider = None
        self.dragging_item = None  # ("dec" | "ha", id)
        self.color_modal = None
        self.text_modal = None  # {"title": str, "text": str, "on_confirm": fn}
        self.toast = None  # (msg, expire_ts)

        # Runway state
        self.runway_env = "paris_palais"
        self.runway_walking = True
        self.runway_progress = 0.0
        self.runway_pose = False
        self.runway_flash_alpha = 0
        self.runway_score_result = None
        self.runway_applause_fired = False

        # Photo Studio state
        self.photo_bg = "salon"
        self.photo_lighting = "soft_daylight"
        self.photo_pose = self.look["model"]["pose"]
        self.photo_zoom = False
        self.photo_target_look = None

        # Ambient sparkles
        self.sparkles = [
            [random.uniform(0.05, 0.95), random.uniform(0.1, 0.9), random.uniform(0.5, 2.0), random.randint(3, 6)]
            for _ in range(18)
        ]

        self.model_mapper = None
        self.clickables = []
        self.active_sliders = []

    def show_toast(self, msg):
        self.toast = (msg, time.time() + 2.2)

    def push_look(self, mutator, chime=False):
        prev = copy.deepcopy(self.look)
        mutator(self.look)
        self.history.append(prev)
        if len(self.history) > 30:
            self.history.pop(0)
        self.future.clear()
        self.progress["activeDraft"] = copy.deepcopy(self.look)
        save_progress(self.progress)
        if chime:
            self.audio.play_chime(random.randint(-2, 5))

    def undo(self):
        if not self.history:
            return
        self.future.insert(0, copy.deepcopy(self.look))
        self.look = self.history.pop()
        self.progress["activeDraft"] = copy.deepcopy(self.look)
        save_progress(self.progress)
        self.audio.play_chime(-2)

    def redo(self):
        if not self.future:
            return
        self.history.append(copy.deepcopy(self.look))
        self.look = self.future.pop(0)
        self.progress["activeDraft"] = copy.deepcopy(self.look)
        save_progress(self.progress)
        self.audio.play_chime(2)

    def reset_look(self):
        self.history.append(copy.deepcopy(self.look))
        self.future.clear()
        self.look = copy.deepcopy(DEFAULT_LOOK)
        self.editing_look_id = None
        self.editing_look_name = None
        self.progress["activeDraft"] = copy.deepcopy(self.look)
        save_progress(self.progress)
        self.show_toast("Look reset to atelier base")

    def open_save_modal(self):
        default_name = (
            self.editing_look_name
            or (f"{self.active_challenge['title']} Couture" if self.active_challenge else "My Couture Look")
        )

        def confirm(name):
            entry = make_saved_look(self.look, name, self.editing_look_id)
            exists = any(l["id"] == entry["id"] for l in self.progress["savedLooks"])
            if exists:
                self.progress["savedLooks"] = [
                    entry if l["id"] == entry["id"] else l for l in self.progress["savedLooks"]
                ]
            else:
                self.progress["savedLooks"].insert(0, entry)
            self.editing_look_id = entry["id"]
            self.editing_look_name = entry["name"]
            save_progress(self.progress)
            self.audio.play_chime(5)
            self.show_toast(f"Saved: {entry['name']}")

        self.text_modal = {"title": "Save to My Fashion Collection", "text": default_name, "on_confirm": confirm}

    def open_color_picker(self, title, cur_hex, on_apply):
        self.color_modal = ColorPickerModal(title, cur_hex, on_apply)

    def _screen_to_svg(self, pos):
        if not self.model_mapper:
            return None
        dx, dy, scale, ox, oy = self.model_mapper
        sx = (pos[0] - dx) / scale + ox
        sy = (pos[1] - dy) / scale + oy
        return (sx, sy)

    def run(self):
        running = True
        while running:
            dt = self.clock.tick(60) / 1000.0
            mouse_pos = pygame.mouse.get_pos()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if not self._handle_keydown(event):
                        pass
                elif event.type == pygame.MOUSEWHEEL:
                    if self.mode == "STUDIO":
                        self.inspector_scroll = max(0, min(self.inspector_max_scroll, self.inspector_scroll - event.y * 34))
                    elif self.mode in ("CHALLENGES", "COLLECTION"):
                        self.list_scroll = max(0, self.list_scroll - event.y * 42)
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    self._handle_mousedown(event.pos)
                elif event.type == pygame.MOUSEMOTION:
                    self._handle_mousemotion(event.pos, event.buttons)
                elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                    self.dragging_slider = None
                    self.dragging_item = None

            self._update(dt)
            self._render(mouse_pos)
            pygame.display.flip()

        self.audio.stop_music()
        pygame.quit()

    def _handle_keydown(self, event):
        if self.text_modal:
            if event.key == pygame.K_ESCAPE:
                self.text_modal = None
            elif event.key == pygame.K_RETURN:
                fn = self.text_modal["on_confirm"]
                txt = self.text_modal["text"]
                self.text_modal = None
                fn(txt)
            elif event.key == pygame.K_BACKSPACE:
                self.text_modal["text"] = self.text_modal["text"][:-1]
            elif event.unicode and len(self.text_modal["text"]) < 36 and event.unicode.isprintable():
                self.text_modal["text"] += event.unicode
            return True
        if event.key == pygame.K_z and (event.mod & pygame.KMOD_CTRL):
            self.undo()
        elif event.key == pygame.K_y and (event.mod & pygame.KMOD_CTRL):
            self.redo()
        return False

    def _handle_mousedown(self, pos):
        if self.color_modal:
            sv_r, hue_r, cancel_r, apply_r = self.color_modal.draw_and_handle(self.screen, self.ui, pos)
            if cancel_r.collidepoint(pos):
                self.color_modal = None
                return
            if apply_r.collidepoint(pos):
                hex_val = self.color_modal.current_hex()
                cb = self.color_modal.on_apply
                self.color_modal = None
                cb(hex_val)
                return
            if sv_r.collidepoint(pos):
                self.color_modal.sat = max(0.0, min(1.0, (pos[0] - sv_r.x) / sv_r.width))
                self.color_modal.val = max(0.0, min(1.0, 1.0 - (pos[1] - sv_r.y) / sv_r.height))
                return
            if hue_r.collidepoint(pos):
                self.color_modal.hue = max(0.0, min(1.0, (pos[1] - hue_r.y) / hue_r.height))
                return
            return

        if self.text_modal:
            for rect, fn in self.clickables:
                if rect.collidepoint(pos):
                    fn()
                    return
            return

        # Sliders first
        for hit_r, min_v, max_v, cb in self.active_sliders:
            if hit_r.collidepoint(pos):
                t = max(0.0, min(1.0, (pos[0] - hit_r.x) / max(1, hit_r.width)))
                cb(min_v + t * (max_v - min_v))
                self.dragging_slider = (hit_r, min_v, max_v, cb)
                return

        # Standard UI buttons
        for rect, fn in reversed(self.clickables):
            if rect.collidepoint(pos):
                fn()
                return

        # Canvas interactive drag / face tap in STUDIO
        if self.mode == "STUDIO" and self.model_mapper:
            svg_pos = self._screen_to_svg(pos)
            if not svg_pos:
                return
            sx, sy = svg_pos
            if self.studio_tab == "fashion":
                for dec in reversed(self.look["fashion"]["decorations"]):
                    if math.hypot(sx - dec["x"], sy - dec["y"]) <= 22:
                        self.selected_dec_id = dec["id"]
                        self.dragging_item = ("dec", dec["id"])
                        return
            elif self.studio_tab == "hair_accessories":
                for acc in reversed(self.look["hairAccessories"]):
                    if math.hypot(sx - acc["x"], sy - acc["y"]) <= 24:
                        self.selected_ha_id = acc["id"]
                        self.dragging_item = ("ha", acc["id"])
                        return
            elif self.studio_tab == "makeup":
                # Direct face-tap zones
                if 190 <= sx <= 230 and 134 <= sy <= 154:
                    self.active_makeup_target = "lipstick"
                    self.push_look(lambda l: l["makeup"].update({"lipstickIntensity": min(1.0, l["makeup"]["lipstickIntensity"] + 0.12)}), True)
                    self.show_toast("Applied Lipstick")
                elif (178 <= sx <= 204 or 216 <= sx <= 242) and 121 <= sy <= 137:
                    self.active_makeup_target = "blush"
                    self.push_look(lambda l: l["makeup"].update({"blushIntensity": min(1.0, l["makeup"]["blushIntensity"] + 0.12)}), True)
                    self.show_toast("Applied Blush")
                elif (182 <= sx <= 205 or 215 <= sx <= 238) and 107 <= sy <= 120:
                    self.active_makeup_target = "eyeshadow"
                    self.push_look(lambda l: l["makeup"].update({"eyeshadowIntensity": min(1.0, l["makeup"]["eyeshadowIntensity"] + 0.12)}), True)
                    self.show_toast("Applied Eyeshadow")
                elif 182 <= sx <= 238 and 97 <= sy < 107:
                    self.active_makeup_target = "eyebrows"
                    self.push_look(lambda l: l["makeup"].update({"eyebrowIntensity": min(1.0, l["makeup"]["eyebrowIntensity"] + 0.12)}), True)
                    self.show_toast("Defined Eyebrows")

    def _handle_mousemotion(self, pos, buttons):
        if not buttons[0]:
            return
        if self.color_modal:
            sv_r, hue_r, _, _ = self.color_modal.draw_and_handle(self.screen, self.ui, pos)
            if sv_r.collidepoint(pos):
                self.color_modal.sat = max(0.0, min(1.0, (pos[0] - sv_r.x) / sv_r.width))
                self.color_modal.val = max(0.0, min(1.0, 1.0 - (pos[1] - sv_r.y) / sv_r.height))
            elif hue_r.collidepoint(pos):
                self.color_modal.hue = max(0.0, min(1.0, (pos[1] - hue_r.y) / hue_r.height))
            return

        if self.dragging_slider:
            hit_r, min_v, max_v, cb = self.dragging_slider
            t = max(0.0, min(1.0, (pos[0] - hit_r.x) / max(1, hit_r.width)))
            cb(min_v + t * (max_v - min_v))
            return

        if self.dragging_item:
            svg_pos = self._screen_to_svg(pos)
            if not svg_pos:
                return
            sx = max(40, min(380, round(svg_pos[0])))
            sy = max(45, min(700, round(svg_pos[1])))
            kind, item_id = self.dragging_item
            if kind == "dec":
                for d in self.look["fashion"]["decorations"]:
                    if d["id"] == item_id:
                        d["x"], d["y"] = sx, sy
                        break
            else:
                for a in self.look["hairAccessories"]:
                    if a["id"] == item_id:
                        a["x"], a["y"] = sx, sy
                        break

    def _update(self, dt):
        for sp in self.sparkles:
            sp[1] -= dt * 0.025 * sp[2]
            if sp[1] < 0.05:
                sp[1] = 0.95
                sp[0] = random.uniform(0.05, 0.95)

        if self.mode == "RUNWAY":
            if self.runway_flash_alpha > 0:
                self.runway_flash_alpha = max(0, self.runway_flash_alpha - int(dt * 380))
            if self.runway_walking:
                self.runway_progress += dt * 0.17
                if random.random() < dt * 0.75:
                    self.runway_flash_alpha = 180
                if self.runway_progress >= 1.0:
                    self.runway_progress = 1.0
                    self.runway_walking = False
                    self.runway_pose = True
                    if not self.runway_applause_fired:
                        self.runway_applause_fired = True
                        self.audio.play_applause()

    def _render(self, mouse_pos):
        self.clickables = []
        self.active_sliders = []
        self.model_mapper = None

        if self.mode == "WELCOME":
            self._render_welcome(mouse_pos)
        elif self.mode == "STUDIO":
            self._render_studio(mouse_pos)
        elif self.mode == "CHALLENGES":
            self._render_challenges(mouse_pos)
        elif self.mode == "COLLECTION":
            self._render_collection(mouse_pos)
        elif self.mode == "RUNWAY":
            self._render_runway(mouse_pos)
        elif self.mode == "PHOTO_STUDIO":
            self._render_photo_studio(mouse_pos)

        if self.toast and time.time() < self.toast[1]:
            w, h = self.screen.get_size()
            t = self.ui.font_bold.render(self.toast[0], True, UI_PEARL)
            pill = pygame.Rect(w // 2 - t.get_width() // 2 - 18, h - 54, t.get_width() + 36, 34)
            pygame.draw.rect(self.screen, UI_INK, pill, border_radius=10)
            self.screen.blit(t, (pill.x + 18, pill.y + 8))

        if self.color_modal:
            self.color_modal.draw_and_handle(self.screen, self.ui, mouse_pos)

        if self.text_modal:
            self._render_text_modal(mouse_pos)

    def _render_text_modal(self, mouse_pos):
        w, h = self.screen.get_size()
        dim = pygame.Surface((w, h), pygame.SRCALPHA)
        dim.fill((42, 31, 45, 130))
        self.screen.blit(dim, (0, 0))

        box = pygame.Rect(w // 2 - 200, h // 2 - 95, 400, 190)
        pygame.draw.rect(self.screen, UI_PEARL, box, border_radius=16)
        pygame.draw.rect(self.screen, UI_GOLD, box, 2, border_radius=16)

        t = self.ui.font_h2.render(self.text_modal["title"], True, UI_INK)
        self.screen.blit(t, (box.x + 22, box.y + 20))

        inp = pygame.Rect(box.x + 22, box.y + 64, box.width - 44, 40)
        pygame.draw.rect(self.screen, UI_WHITE, inp, border_radius=10)
        pygame.draw.rect(self.screen, UI_GOLD, inp, 1, border_radius=10)
        cursor = "|" if int(time.time() * 2) % 2 == 0 else ""
        it = self.ui.font_body.render(self.text_modal["text"] + cursor, True, UI_INK)
        self.screen.blit(it, (inp.x + 12, inp.y + 11))

        cancel_r = pygame.Rect(box.right - 194, box.bottom - 54, 80, 34)
        ok_r = pygame.Rect(box.right - 104, box.bottom - 54, 82, 34)
        draw_button(self.screen, cancel_r, "Cancel", self.ui, mouse_pos=mouse_pos)
        draw_button(self.screen, ok_r, "Save", self.ui, primary=True, mouse_pos=mouse_pos)

        def close():
            self.text_modal = None

        def confirm():
            fn = self.text_modal["on_confirm"]
            txt = self.text_modal["text"]
            self.text_modal = None
            fn(txt)

        self.clickables.extend([(cancel_r, close), (ok_r, confirm)])

    def _render_welcome(self, mouse_pos):
        w, h = self.screen.get_size()
        draw_gradient_rect(self.screen, pygame.Rect(0, 0, w, h), UI_PEARL, UI_LAVENDER)

        # Ambient sparkles
        for sx, sy, _, rad in self.sparkles:
            pygame.draw.circle(self.screen, UI_GOLD_LIGHT, (int(sx * w), int(sy * h)), rad)
            pygame.draw.circle(self.screen, UI_WHITE, (int(sx * w), int(sy * h)), max(1, rad // 2))

        # Top header bar
        pygame.draw.line(self.screen, UI_BORDER, (0, 62), (w, 62), 1)
        brand = self.ui.font_h1.render("GlamVerse", True, UI_INK)
        self.screen.blit(brand, (40, 15))
        stats = f"{self.progress['coins']} Coins   ·   {self.progress['stars']} Stars   ·   {len(self.progress['savedLooks'])} Saved Looks"
        st_surf = self.ui.font_body.render(stats, True, UI_MUTED)
        self.screen.blit(st_surf, (w - st_surf.get_width() - 40, 23))

        # Left column
        lx = max(48, w // 12)
        cy = h // 2 - 145
        kicker = self.ui.font_bold.render("Haute Couture Atelier & Runway Studio", True, (140, 98, 57))
        self.screen.blit(kicker, (lx, cy))

        title = self.ui.font_title.render("GlamVerse", True, UI_INK)
        self.screen.blit(title, (lx, cy + 28))

        tag = self.ui.font_italic.render("Imagine it. Design it. Wear it.", True, (93, 67, 99))
        self.screen.blit(tag, (lx, cy + 88))

        desc = self.ui.font_body.render(
            "Design bespoke gowns, set custom gemstones, blend makeup, style hair, and debut on the runway.",
            True,
            UI_MUTED,
        )
        self.screen.blit(desc, (lx, cy + 132))

        b1 = pygame.Rect(lx, cy + 184, 185, 46)
        b2 = pygame.Rect(lx + 198, cy + 184, 190, 46)
        b3 = pygame.Rect(lx + 401, cy + 184, 210, 46)

        draw_button(self.screen, b1, "Start Designing", self.ui, primary=True, mouse_pos=mouse_pos, radius=12)
        draw_button(self.screen, b2, "Fashion Challenges", self.ui, mouse_pos=mouse_pos, radius=12)
        draw_button(self.screen, b3, "My Fashion Collection", self.ui, mouse_pos=mouse_pos, radius=12)

        def go_studio():
            self.audio.play_chime(2)
            self.mode = "STUDIO"

        def go_chal():
            self.audio.play_chime(4)
            self.list_scroll = 0
            self.mode = "CHALLENGES"

        def go_col():
            self.audio.play_chime(1)
            self.list_scroll = 0
            self.mode = "COLLECTION"

        self.clickables.extend([(b1, go_studio), (b2, go_chal), (b3, go_col)])

        # Right preview card
        card_w = min(380, max(260, w // 3 - 40))
        card_h = min(590, h - 120)
        card = pygame.Rect(w - card_w - max(40, w // 14), (h + 62 - card_h) // 2, card_w, card_h)
        draw_gradient_rect(self.screen, card, UI_WHITE, UI_BLUSH)
        pygame.draw.rect(self.screen, UI_GOLD, card, 1, border_radius=24)
        blit_model_fitted(self.screen, card.inflate(-24, -30), self.look)

    def _render_studio(self, mouse_pos):
        w, h = self.screen.get_size()
        self.screen.fill(UI_PEARL)

        # Top Bar
        top_h = 56
        pygame.draw.rect(self.screen, UI_WHITE, (0, 0, w, top_h))
        pygame.draw.line(self.screen, UI_BORDER, (0, top_h), (w, top_h), 1)

        brand_r = pygame.Rect(18, 10, 145, 36)
        bt = self.ui.font_h1.render("GlamVerse", True, UI_INK)
        self.screen.blit(bt, (20, 12))
        self.clickables.append((brand_r, lambda: setattr(self, "mode", "WELCOME")))

        # Top right action buttons
        rx = w - 16
        runway_r = pygame.Rect(rx - 134, 10, 134, 36)
        rx -= 142
        photo_r = pygame.Rect(rx - 110, 10, 110, 36)
        rx -= 118
        save_r = pygame.Rect(rx - 78, 10, 78, 36)
        rx -= 86
        reset_r = pygame.Rect(rx - 66, 10, 66, 36)
        rx -= 74
        redo_r = pygame.Rect(rx - 62, 10, 62, 36)
        rx -= 70
        undo_r = pygame.Rect(rx - 62, 10, 62, 36)

        draw_button(self.screen, runway_r, "Walk Runway", self.ui, primary=True, mouse_pos=mouse_pos)
        draw_button(self.screen, photo_r, "Photo Studio", self.ui, mouse_pos=mouse_pos)
        draw_button(self.screen, save_r, "Save", self.ui, mouse_pos=mouse_pos)
        draw_button(self.screen, reset_r, "Reset", self.ui, mouse_pos=mouse_pos)
        draw_button(self.screen, redo_r, "Redo", self.ui, mouse_pos=mouse_pos)
        draw_button(self.screen, undo_r, "Undo", self.ui, mouse_pos=mouse_pos)

        def start_runway():
            self.mode = "RUNWAY"
            self.runway_env = self.active_challenge["runwayEnv"] if self.active_challenge else "paris_palais"
            self.runway_walking = True
            self.runway_progress = 0.0
            self.runway_pose = False
            self.runway_score_result = None
            self.runway_applause_fired = False

        def open_photo():
            self.photo_target_look = None
            self.photo_pose = self.look["model"]["pose"]
            self.mode = "PHOTO_STUDIO"

        self.clickables.extend([
            (undo_r, self.undo),
            (redo_r, self.redo),
            (reset_r, self.reset_look),
            (save_r, self.open_save_modal),
            (photo_r, open_photo),
            (runway_r, start_runway),
        ])

        # Challenge Banner if active
        body_top = top_h
        if self.active_challenge:
            body_top += 34
            pygame.draw.rect(self.screen, UI_LAVENDER, (0, top_h, w, 34))
            pygame.draw.line(self.screen, UI_BORDER, (0, body_top), (w, body_top), 1)
            msg = f"Challenge: {self.active_challenge['title']}  ·  {self.active_challenge['brief']}"
            self.screen.blit(self.ui.font_small_b.render(msg[:115], True, UI_INK), (20, top_h + 9))
            exit_r = pygame.Rect(w - 112, top_h + 5, 96, 24)
            draw_button(self.screen, exit_r, "Exit Brief", self.ui, mouse_pos=mouse_pos, radius=6)
            self.clickables.append((exit_r, lambda: setattr(self, "active_challenge", None)))

        # Left Rail (Studio Tabs)
        rail_w = 152
        pygame.draw.rect(self.screen, UI_WHITE, (0, body_top, rail_w, h - body_top))
        pygame.draw.line(self.screen, UI_BORDER, (rail_w, body_top), (rail_w, h), 1)

        for idx, (tab_id, tab_lbl) in enumerate(STUDIO_TABS):
            tr = pygame.Rect(12, body_top + 14 + idx * 46, rail_w - 24, 38)
            draw_button(self.screen, tr, tab_lbl, self.ui, active=(self.studio_tab == tab_id), mouse_pos=mouse_pos)

            def switch_tab(tid=tab_id):
                self.studio_tab = tid
                self.inspector_scroll = 0
                if tid in ("makeup", "hair_accessories"):
                    self.zoom_face = True
                elif tid in ("fashion", "model"):
                    self.zoom_face = False

            self.clickables.append((tr, switch_tab))

        # Right Inspector Panel
        insp_w = 370
        insp_rect = pygame.Rect(w - insp_w, body_top, insp_w, h - body_top)
        pygame.draw.rect(self.screen, UI_WHITE, insp_rect)
        pygame.draw.line(self.screen, UI_BORDER, (insp_rect.x, body_top), (insp_rect.x, h), 1)

        tab_title = dict(STUDIO_TABS)[self.studio_tab] + " Studio"
        pygame.draw.line(self.screen, UI_BORDER, (insp_rect.x, body_top + 44), (w, body_top + 44), 1)
        self.screen.blit(self.ui.font_h2.render(tab_title, True, UI_INK), (insp_rect.x + 16, body_top + 11))

        # Center Dressing Room Stage
        stage_rect = pygame.Rect(rail_w, body_top, w - rail_w - insp_w, h - body_top)
        draw_gradient_rect(self.screen, stage_rect, (252, 245, 248), UI_LAVENDER)

        # Zoom & Pose quick controls on stage
        zoom_r = pygame.Rect(stage_rect.x + 16, stage_rect.y + 14, 104, 32)
        draw_button(self.screen, zoom_r, "Full Body" if self.zoom_face else "Zoom Face", self.ui, mouse_pos=mouse_pos)
        self.clickables.append((zoom_r, lambda: setattr(self, "zoom_face", not self.zoom_face)))

        poses = [("classic", "Poise"), ("hip", "Hip"), ("runway", "Stride"), ("curtsy", "Gown")]
        for i, (pid, plbl) in enumerate(poses):
            pr = pygame.Rect(stage_rect.right - 266 + i * 64, stage_rect.y + 14, 60, 30)
            draw_button(self.screen, pr, plbl, self.ui, active=(self.look["model"]["pose"] == pid), mouse_pos=mouse_pos, radius=7)
            self.clickables.append((pr, lambda v=pid: self.push_look(lambda l: l["model"].update({"pose": v}), True)))

        # Model Canvas
        model_box = stage_rect.inflate(-40, -76)
        model_box.y += 22
        self.model_mapper = blit_model_fitted(
            self.screen,
            model_box,
            self.look,
            zoom_face=self.zoom_face,
            selected_dec_id=self.selected_dec_id if self.studio_tab == "fashion" else None,
            selected_ha_id=self.selected_ha_id if self.studio_tab == "hair_accessories" else None,
        )

        # Build Inspector Controls inside clip rect
        scroll_area = pygame.Rect(insp_rect.x, body_top + 45, insp_w, h - body_top - 45)
        self.screen.set_clip(scroll_area)
        builder = InspectorBuilder(self.screen, scroll_area, self.inspector_scroll, self.ui, mouse_pos)
        self._populate_inspector(builder)
        self.screen.set_clip(None)

        self.inspector_max_scroll = max(0, builder.content_height - scroll_area.height + 24)
        self.clickables.extend(builder.click_actions)
        self.active_sliders.extend(builder.sliders)

    def _populate_inspector(self, b):
        if self.studio_tab == "fashion":
            f = self.look["fashion"]
            b.section("Outfit Silhouette")
            b.option_grid(
                [("princess_gown", "Princess Gown"), ("party_dress", "Party Dress"), ("wedding_dress", "Wedding"), ("casual_outfit", "Casual Chic"), ("skirt_top", "Skirt & Top"), ("runway_couture", "Runway")],
                f["silhouette"],
                lambda v: self.push_look(lambda l: l["fashion"].update({"silhouette": v}), True),
            )
            b.section("Neckline")
            b.option_grid(
                [("sweetheart", "Sweetheart"), ("v_neck", "V-Neck"), ("off_shoulder", "Off-Shld"), ("halter", "Halter"), ("boat", "Boat"), ("strapless", "Strapless")],
                f["neckline"],
                lambda v: self.push_look(lambda l: l["fashion"].update({"neckline": v}), True),
                cols=3,
            )
            b.section("Sleeves")
            b.option_grid(
                [("sleeveless", "Sleeveless"), ("puff", "Puff"), ("long_sheer", "Long Sheer"), ("flutter", "Flutter"), ("cap", "Cap"), ("bell", "Bell")],
                f["sleeves"],
                lambda v: self.push_look(lambda l: l["fashion"].update({"sleeves": v}), True),
                cols=3,
            )
            b.section("Length & Skirt Shape")
            b.option_grid(
                [("mini", "Mini"), ("midi", "Midi"), ("tea", "Tea"), ("floor", "Floor"), ("train", "Train")],
                f["skirtLength"],
                lambda v: self.push_look(lambda l: l["fashion"].update({"skirtLength": v}), True),
                cols=3,
            )
            b.option_grid(
                [("ballgown", "Ballgown"), ("a_line", "A-Line"), ("mermaid", "Mermaid"), ("pleated", "Pleated"), ("fitted", "Fitted"), ("asymmetric", "Asymmetric")],
                f["skirtShape"],
                lambda v: self.push_look(lambda l: l["fashion"].update({"skirtShape": v}), True),
                cols=3,
            )
            b.section("Fabric")
            b.option_grid(
                [("silk", "Silk"), ("satin", "Satin"), ("velvet", "Velvet"), ("lace", "Lace"), ("glitter", "Glitter"), ("organza", "Organza")],
                f["fabric"],
                lambda v: self.push_look(lambda l: l["fashion"].update({"fabric": v}), True),
                cols=3,
            )
            b.color_row("Primary Colour", f["primaryColor"], COUTURE_COLORS, lambda h: self.push_look(lambda l: l["fashion"].update({"primaryColor": h})), self.open_color_picker)
            b.color_row("Trim Accent", f["secondaryColor"], COUTURE_COLORS, lambda h: self.push_look(lambda l: l["fashion"].update({"secondaryColor": h})), self.open_color_picker)

            b.section("Decorative Pattern")
            b.option_grid(
                [("none", "Solid"), ("floral_embroidery", "Floral"), ("stars_celestial", "Stars"), ("damask", "Damask"), ("polka_pearl", "Pearls"), ("ombre_shimmer", "Ombre")],
                f["pattern"],
                lambda v: self.push_look(lambda l: l["fashion"].update({"pattern": v}), True),
            )
            b.section("Add Embellishments (Drag on Dress)")
            b.action_grid(
                [("flower", "+ Flower"), ("bow", "+ Bow"), ("pearl", "+ Pearl"), ("diamond", "+ Diamond"), ("embroidery", "+ Filigree"), ("ribbon", "+ Ribbon"), ("butterfly", "+ Butterfly"), ("star", "+ Star")],
                self._add_decoration,
                cols=2,
            )
            sel = next((d for d in f["decorations"] if d["id"] == self.selected_dec_id), None)
            if sel:
                b.section(f"Selected: {sel['kind'].title()}")
                b.slider("Size", sel["scale"], 0.5, 2.0, lambda v: self._update_dec(sel["id"], {"scale": v}), suffix="x")
                b.slider("Rotation", sel["rotation"], -180, 180, lambda v: self._update_dec(sel["id"], {"rotation": int(v)}), suffix="deg")
                b.color_row("Decoration Colour", sel["color"], COUTURE_COLORS, lambda h: self._update_dec(sel["id"], {"color": h}), self.open_color_picker)
                b.action_grid([("del", "Delete Decoration")], lambda _: self._delete_dec(sel["id"]), cols=1)

        elif self.studio_tab == "jewellery":
            j = self.look["jewellery"]
            b.section("Precious Metal")
            b.option_grid([("gold", "Gold"), ("silver", "Silver"), ("rose_gold", "Rose Gold")], j["metal"], lambda v: self.push_look(lambda l: l["jewellery"].update({"metal": v}), True), cols=3)
            b.section("Gemstone Shape")
            b.option_grid([("round", "Round"), ("oval", "Oval"), ("teardrop", "Teardrop"), ("marquise", "Marquise"), ("heart", "Heart"), ("princess", "Princess")], j["gemShape"], lambda v: self.push_look(lambda l: l["jewellery"].update({"gemShape": v}), True), cols=3)
            b.color_row("Gemstone Colour", j["gemColor"], GEM_PRESETS, lambda h: self.push_look(lambda l: l["jewellery"].update({"gemColor": h})), self.open_color_picker)
            b.slider("Gemstone Size", j["gemSize"], 0.65, 1.45, lambda v: self.push_look(lambda l: l["jewellery"].update({"gemSize": v})), suffix="x")
            b.section("Necklace")
            b.option_grid([("none", "None"), ("choker", "Choker"), ("pendant", "Pendant"), ("layered", "Layered"), ("collar", "Collar")], j["necklace"], lambda v: self.push_look(lambda l: l["jewellery"].update({"necklace": v}), True), cols=3)
            b.section("Earrings")
            b.option_grid([("none", "None"), ("studs", "Studs"), ("drops", "Drops"), ("hoops", "Hoops"), ("chandelier", "Chandelier")], j["earrings"], lambda v: self.push_look(lambda l: l["jewellery"].update({"earrings": v}), True), cols=3)
            b.section("Crowns & Tiaras")
            b.option_grid([("none", "None"), ("tiara", "Tiara"), ("royal_crown", "Crown"), ("halo_diadem", "Diadem")], j["crown"], lambda v: self.push_look(lambda l: l["jewellery"].update({"crown": v}), True))
            b.section("Bracelet, Ring & Anklet")
            b.option_grid([("none", "No Bracelet"), ("bangle", "Bangle"), ("charm", "Charm"), ("cuff", "Cuff")], j["bracelets"], lambda v: self.push_look(lambda l: l["jewellery"].update({"bracelets": v}), True))
            b.option_grid([("none", "No Ring"), ("solitaire", "Solitaire"), ("halo", "Halo"), ("cluster", "Cluster")], j["ring"], lambda v: self.push_look(lambda l: l["jewellery"].update({"ring": v}), True))
            b.option_grid([("none", "No Anklet"), ("delicate_chain", "Chain"), ("pearl_anklet", "Pearls"), ("gem_anklet", "Gems")], j["anklet"], lambda v: self.push_look(lambda l: l["jewellery"].update({"anklet": v}), True))

        elif self.studio_tab == "makeup":
            m = self.look["makeup"]
            b.section("Beauty Tool (Or Tap Face Directly)")
            b.option_grid(
                [("lipstick", "Lipstick"), ("eyeshadow", "Eyeshadow"), ("eyeliner", "Eyeliner"), ("mascara", "Mascara"), ("blush", "Blush"), ("foundation", "Foundation"), ("highlighter", "Highlight"), ("eyebrows", "Eyebrows"), ("faceArt", "Face Art")],
                self.active_makeup_target,
                lambda v: setattr(self, "active_makeup_target", v),
                cols=3,
            )
            t = self.active_makeup_target
            if t == "lipstick":
                b.color_row("Lipstick Shade", m["lipstickColor"], LIP_SWATCHES, lambda h: self.push_look(lambda l: l["makeup"].update({"lipstickColor": h})), self.open_color_picker)
                b.slider("Lipstick Intensity", m["lipstickIntensity"], 0.0, 1.0, lambda v: self.push_look(lambda l: l["makeup"].update({"lipstickIntensity": v})))
                b.slider("Lip Gloss", m["lipGloss"], 0.0, 1.0, lambda v: self.push_look(lambda l: l["makeup"].update({"lipGloss": v})))
            elif t == "eyeshadow":
                b.color_row("Lid Colour", m["eyeshadowColor"], SHADOW_SWATCHES, lambda h: self.push_look(lambda l: l["makeup"].update({"eyeshadowColor": h})), self.open_color_picker)
                b.color_row("Shimmer Accent", m["eyeshadowSecondary"], COUTURE_COLORS, lambda h: self.push_look(lambda l: l["makeup"].update({"eyeshadowSecondary": h})), self.open_color_picker)
                b.slider("Eyeshadow Intensity", m["eyeshadowIntensity"], 0.0, 1.0, lambda v: self.push_look(lambda l: l["makeup"].update({"eyeshadowIntensity": v})))
            elif t == "eyeliner":
                b.option_grid([("none", "None"), ("classic", "Classic"), ("winged", "Winged"), ("graphic", "Graphic")], m["eyelinerStyle"], lambda v: self.push_look(lambda l: l["makeup"].update({"eyelinerStyle": v}), True))
                b.slider("Liner Intensity", m["eyelinerIntensity"], 0.0, 1.0, lambda v: self.push_look(lambda l: l["makeup"].update({"eyelinerIntensity": v})))
            elif t == "mascara":
                b.slider("Mascara Lash Volume", m["mascaraIntensity"], 0.0, 1.0, lambda v: self.push_look(lambda l: l["makeup"].update({"mascaraIntensity": v})))
            elif t == "blush":
                b.color_row("Blush Shade", m["blushColor"], BLUSH_SWATCHES, lambda h: self.push_look(lambda l: l["makeup"].update({"blushColor": h})), self.open_color_picker)
                b.slider("Blush Intensity", m["blushIntensity"], 0.0, 1.0, lambda v: self.push_look(lambda l: l["makeup"].update({"blushIntensity": v})))
            elif t == "foundation":
                b.color_row("Foundation Shade", m["foundationShade"], SKIN_TONES, lambda h: self.push_look(lambda l: l["makeup"].update({"foundationShade": h})), self.open_color_picker)
                b.slider("Coverage", m["foundationIntensity"], 0.0, 1.0, lambda v: self.push_look(lambda l: l["makeup"].update({"foundationIntensity": v})))
            elif t == "highlighter":
                b.slider("Highlighter Glow", m["highlighterIntensity"], 0.0, 1.0, lambda v: self.push_look(lambda l: l["makeup"].update({"highlighterIntensity": v})))
            elif t == "eyebrows":
                b.option_grid([("soft", "Soft Arch"), ("sculpted", "Sculpted"), ("straight", "Straight")], self.look["model"]["browArch"], lambda v: self.push_look(lambda l: l["model"].update({"browArch": v}), True), cols=3)
                b.color_row("Brow Tint", m["eyebrowColor"], HAIR_COLORS, lambda h: self.push_look(lambda l: l["makeup"].update({"eyebrowColor": h})), self.open_color_picker)
                b.slider("Brow Intensity", m["eyebrowIntensity"], 0.0, 1.0, lambda v: self.push_look(lambda l: l["makeup"].update({"eyebrowIntensity": v})))
            else:
                b.option_grid([("none", "None"), ("shimmer_dust", "Shimmer"), ("pearl_drops", "Pearls"), ("editorial_gems", "Gems")], m["faceArt"], lambda v: self.push_look(lambda l: l["makeup"].update({"faceArt": v}), True))
                b.color_row("Art Colour", m["faceArtColor"], GEM_PRESETS, lambda h: self.push_look(lambda l: l["makeup"].update({"faceArtColor": h})), self.open_color_picker)

        elif self.studio_tab == "hair":
            hr = self.look["hair"]
            b.section("Hairstyle")
            b.option_grid(
                [("princess_halfup", "Princess"), ("straight", "Straight"), ("wavy", "Wavy"), ("curly", "Curly"), ("braids", "Braids"), ("ponytail", "Ponytail"), ("bun", "Bun"), ("bob", "Bob")],
                hr["baseStyle"],
                lambda v: self.push_look(lambda l: l["hair"].update({"baseStyle": v}), True),
            )
            b.section("Length & Bangs")
            b.option_grid([("short", "Short"), ("shoulder", "Shoulder"), ("long", "Long"), ("rapunzel", "Rapunzel")], hr["length"], lambda v: self.push_look(lambda l: l["hair"].update({"length": v}), True))
            b.option_grid([("none", "No Bangs"), ("curtain", "Curtain"), ("wispy", "Wispy"), ("side_swept", "Side")], hr["bangs"], lambda v: self.push_look(lambda l: l["hair"].update({"bangs": v}), True))
            b.slider("Volume", hr["volume"], 0.8, 1.25, lambda v: self.push_look(lambda l: l["hair"].update({"volume": v})), suffix="x")
            b.color_row("Primary Hair Colour", hr["primaryColor"], HAIR_COLORS, lambda h: self.push_look(lambda l: l["hair"].update({"primaryColor": h})), self.open_color_picker)
            b.color_row("Highlights", hr["highlightColor"], HAIR_COLORS, lambda h: self.push_look(lambda l: l["hair"].update({"highlightColor": h})), self.open_color_picker)
            b.slider("Highlight Intensity", hr["highlightIntensity"], 0.0, 1.0, lambda v: self.push_look(lambda l: l["hair"].update({"highlightIntensity": v})))
            b.toggle("Enable Ombre Tips", hr["ombreEnabled"], lambda val: self.push_look(lambda l: l["hair"].update({"ombreEnabled": val})))
            if hr["ombreEnabled"]:
                b.color_row("Ombre Colour", hr["ombreColor"], COUTURE_COLORS, lambda h: self.push_look(lambda l: l["hair"].update({"ombreColor": h})), self.open_color_picker)

        elif self.studio_tab == "hair_accessories":
            b.section("Add Hair Accessories (Drag on Hair)")
            b.action_grid(
                [("flower_crown", "+ Flower Crown"), ("hair_clip", "+ Hair Clip"), ("butterfly_clip", "+ Butterfly"), ("ribbon_bow", "+ Ribbon Bow"), ("diamond_pin", "+ Diamond Pin"), ("mini_tiara", "+ Mini Tiara"), ("headband", "+ Headband"), ("pearl_strand", "+ Pearl Strand")],
                self._add_hair_acc,
            )
            sel = next((a for a in self.look["hairAccessories"] if a["id"] == self.selected_ha_id), None)
            if sel:
                b.section(f"Selected: {sel['kind'].replace('_', ' ').title()}")
                b.slider("Size", sel["scale"], 0.5, 1.8, lambda v: self._update_ha(sel["id"], {"scale": v}), suffix="x")
                b.slider("Rotation", sel["rotation"], -180, 180, lambda v: self._update_ha(sel["id"], {"rotation": int(v)}), suffix="deg")
                b.color_row("Primary Colour", sel["color"], COUTURE_COLORS, lambda h: self._update_ha(sel["id"], {"color": h}), self.open_color_picker)
                b.action_grid([("del", "Remove Accessory")], lambda _: self._delete_ha(sel["id"]), cols=1)

        else:  # model
            md = self.look["model"]
            b.color_row("Skin Tone", md["skinTone"], SKIN_TONES, lambda h: self.push_look(lambda l: l["model"].update({"skinTone": h})), self.open_color_picker)
            b.color_row("Eye Colour", md["eyeColor"], EYE_COLORS, lambda h: self.push_look(lambda l: l["model"].update({"eyeColor": h})), self.open_color_picker)
            b.section("Eye & Lip Shape")
            b.option_grid([("almond", "Almond"), ("doe", "Doe"), ("cat", "Feline"), ("classic", "Classic")], md["eyeShape"], lambda v: self.push_look(lambda l: l["model"].update({"eyeShape": v}), True))
            b.option_grid([("classic", "Classic"), ("plump", "Plump"), ("bow", "Cupid Bow")], md["lipShape"], lambda v: self.push_look(lambda l: l["model"].update({"lipShape": v}), True), cols=3)
            b.toggle("Cheek Freckles", md["freckles"], lambda val: self.push_look(lambda l: l["model"].update({"freckles": val})))
            b.section("Body Type")
            b.option_grid([("hourglass", "Hourglass"), ("petite", "Petite"), ("tall", "Tall"), ("athletic", "Athletic")], md["bodyType"], lambda v: self.push_look(lambda l: l["model"].update({"bodyType": v}), True))

    def _add_decoration(self, kind):
        dec_id = f"dec-{int(time.time() * 1000)}"
        item = {
            "id": dec_id,
            "kind": kind,
            "x": 210 + random.randint(-18, 18),
            "y": 330 + random.randint(-30, 30),
            "scale": 1.0,
            "rotation": 0,
            "color": "#FDFBF9" if kind == "pearl" else ("#F4F7FC" if kind == "diamond" else self.look["fashion"]["secondaryColor"]),
        }
        self.push_look(lambda l: l["fashion"]["decorations"].append(item), True)
        self.selected_dec_id = dec_id

    def _update_dec(self, dec_id, patch):
        for d in self.look["fashion"]["decorations"]:
            if d["id"] == dec_id:
                d.update(patch)
                break

    def _delete_dec(self, dec_id):
        self.push_look(lambda l: l["fashion"].update({"decorations": [d for d in l["fashion"]["decorations"] if d["id"] != dec_id]}))
        self.selected_dec_id = None

    def _add_hair_acc(self, kind):
        ha_id = f"ha-{int(time.time() * 1000)}"
        px, py = (210, 78) if kind in ("flower_crown", "headband", "mini_tiara", "pearl_strand") else (242, 94)
        item = {
            "id": ha_id,
            "kind": kind,
            "x": px,
            "y": py,
            "scale": 1.0,
            "rotation": 0,
            "color": self.look["fashion"]["primaryColor"],
            "secondaryColor": "#E5CFA8",
        }
        self.push_look(lambda l: l["hairAccessories"].append(item), True)
        self.selected_ha_id = ha_id

    def _update_ha(self, ha_id, patch):
        for a in self.look["hairAccessories"]:
            if a["id"] == ha_id:
                a.update(patch)
                break

    def _delete_ha(self, ha_id):
        self.push_look(lambda l: l.update({"hairAccessories": [a for a in l["hairAccessories"] if a["id"] != ha_id]}))
        self.selected_ha_id = None

    def _render_challenges(self, mouse_pos):
        w, h = self.screen.get_size()
        self.screen.fill(UI_PEARL)
        pygame.draw.rect(self.screen, UI_WHITE, (0, 0, w, 60))
        pygame.draw.line(self.screen, UI_BORDER, (0, 60), (w, 60), 1)

        back_r = pygame.Rect(24, 13, 86, 34)
        draw_button(self.screen, back_r, "Home", self.ui, mouse_pos=mouse_pos)
        self.clickables.append((back_r, lambda: setattr(self, "mode", "WELCOME")))

        self.screen.blit(self.ui.font_h1.render("Fashion Challenges", True, UI_INK), (126, 14))
        st = self.ui.font_body.render(f"{self.progress['coins']} Coins   ·   {self.progress['stars']} / 30 Stars", True, UI_MUTED)
        self.screen.blit(st, (w - st.get_width() - 30, 21))

        area = pygame.Rect(0, 60, w, h - 60)
        self.screen.set_clip(area)
        cols = 2
        card_w = min(540, (w - 90) // 2)
        card_h = 175
        start_x = (w - (card_w * 2 + 24)) // 2

        for idx, ch in enumerate(FASHION_CHALLENGES):
            col_i = idx % cols
            row_i = idx // cols
            cx = start_x + col_i * (card_w + 24)
            cy = 84 + row_i * (card_h + 18) - self.list_scroll
            card = pygame.Rect(cx, cy, card_w, card_h)
            if card.bottom < 60 or card.top > h:
                continue
            pygame.draw.rect(self.screen, UI_WHITE, card, border_radius=16)
            pygame.draw.rect(self.screen, UI_BORDER, card, 1, border_radius=16)

            self.screen.blit(self.ui.font_small.render(ch["subtitle"], True, UI_MUTED), (card.x + 18, card.y + 14))
            self.screen.blit(self.ui.font_h2.render(ch["title"], True, UI_INK), (card.x + 18, card.y + 32))

            rec = self.progress["completedChallenges"].get(ch["id"])
            stars = rec["stars"] if rec else 0
            star_str = f"Stars: {stars}/3  |  Best: {rec['bestScore']}/100" if rec else f"+{ch['rewardCoins']} Coins"
            self.screen.blit(self.ui.font_small_b.render(star_str, True, (140, 98, 57)), (card.right - 170, card.y + 18))

            self.screen.blit(self.ui.font_body.render(ch["brief"][:64], True, UI_MUTED), (card.x + 18, card.y + 68))
            if len(ch["brief"]) > 64:
                self.screen.blit(self.ui.font_body.render(ch["brief"][64:128], True, UI_MUTED), (card.x + 18, card.y + 88))

            btn = pygame.Rect(card.right - 156, card.bottom - 48, 138, 34)
            draw_button(self.screen, btn, "Start Challenge", self.ui, primary=True, mouse_pos=mouse_pos)

            def enter_ch(challenge=ch):
                self.active_challenge = challenge
                self.editing_look_id = None
                self.editing_look_name = None
                self.audio.play_chime(3)
                self.mode = "STUDIO"

            self.clickables.append((btn, enter_ch))

        self.screen.set_clip(None)

    def _render_collection(self, mouse_pos):
        w, h = self.screen.get_size()
        self.screen.fill(UI_PEARL)
        pygame.draw.rect(self.screen, UI_WHITE, (0, 0, w, 60))
        pygame.draw.line(self.screen, UI_BORDER, (0, 60), (w, 60), 1)

        back_r = pygame.Rect(24, 13, 86, 34)
        new_r = pygame.Rect(w - 154, 13, 130, 34)
        draw_button(self.screen, back_r, "Home", self.ui, mouse_pos=mouse_pos)
        draw_button(self.screen, new_r, "+ New Creation", self.ui, primary=True, mouse_pos=mouse_pos)
        self.clickables.append((back_r, lambda: setattr(self, "mode", "WELCOME")))
        self.clickables.append((new_r, lambda: (self.reset_look(), setattr(self, "mode", "STUDIO"))))

        self.screen.blit(self.ui.font_h1.render("My Fashion Collection", True, UI_INK), (126, 14))

        area = pygame.Rect(0, 60, w, h - 60)
        self.screen.set_clip(area)
        cols = 3
        card_w = min(350, (w - 110) // 3)
        card_h = 370
        start_x = (w - (card_w * 3 + 40)) // 2

        for idx, saved in enumerate(self.progress["savedLooks"]):
            col_i = idx % cols
            row_i = idx // cols
            cx = start_x + col_i * (card_w + 20)
            cy = 82 + row_i * (card_h + 20) - self.list_scroll
            card = pygame.Rect(cx, cy, card_w, card_h)
            if card.bottom < 60 or card.top > h:
                continue

            pygame.draw.rect(self.screen, UI_WHITE, card, border_radius=16)
            pygame.draw.rect(self.screen, UI_BORDER, card, 1, border_radius=16)

            preview_box = pygame.Rect(card.x + 12, card.y + 10, card.width - 24, 225)
            draw_gradient_rect(self.screen, preview_box, UI_PEARL, UI_BLUSH)
            blit_model_fitted(self.screen, preview_box, saved)

            self.screen.blit(self.ui.font_h2.render(saved["name"][:24], True, UI_INK), (card.x + 16, card.y + 244))
            sub = f"{saved['fashion']['silhouette'].replace('_', ' ').title()} · {saved['fashion']['fabric'].title()}"
            self.screen.blit(self.ui.font_small.render(sub, True, UI_MUTED), (card.x + 16, card.y + 270))

            bw = (card.width - 40) // 2
            e_r = pygame.Rect(card.x + 16, card.y + 296, bw, 30)
            p_r = pygame.Rect(card.x + 24 + bw, card.y + 296, bw, 30)
            d_r = pygame.Rect(card.x + 16, card.y + 332, bw, 28)
            x_r = pygame.Rect(card.x + 24 + bw, card.y + 332, bw, 28)

            draw_button(self.screen, e_r, "Edit", self.ui, primary=True, mouse_pos=mouse_pos, radius=7)
            draw_button(self.screen, p_r, "Photo Studio", self.ui, mouse_pos=mouse_pos, radius=7)
            draw_button(self.screen, d_r, "Duplicate", self.ui, mouse_pos=mouse_pos, radius=7)
            draw_button(self.screen, x_r, "Delete", self.ui, danger=True, mouse_pos=mouse_pos, radius=7)

            def edit_item(item=saved):
                self.look = copy.deepcopy({k: item[k] for k in DEFAULT_LOOK})
                self.editing_look_id = item["id"]
                self.editing_look_name = item["name"]
                self.active_challenge = None
                self.mode = "STUDIO"

            def photo_item(item=saved):
                self.photo_target_look = copy.deepcopy({k: item[k] for k in DEFAULT_LOOK})
                self.photo_pose = item["model"]["pose"]
                self.mode = "PHOTO_STUDIO"

            def dup_item(item=saved):
                cp = make_saved_look(item, f"{item['name']} Copy")
                self.progress["savedLooks"].insert(0, cp)
                save_progress(self.progress)
                self.audio.play_chime(3)

            def del_item(item_id=saved["id"]):
                self.progress["savedLooks"] = [l for l in self.progress["savedLooks"] if l["id"] != item_id]
                save_progress(self.progress)

            self.clickables.extend([(e_r, edit_item), (p_r, photo_item), (d_r, dup_item), (x_r, del_item)])

        self.screen.set_clip(None)

    def _render_runway(self, mouse_pos):
        w, h = self.screen.get_size()
        env_palettes = {
            "paris_palais": ((28, 20, 34), (62, 42, 68)),
            "enchanted_palace": ((46, 30, 68), (218, 178, 212)),
            "midnight_gala": ((18, 12, 24), (58, 34, 72)),
            "golden_horizon": ((78, 52, 72), (229, 207, 168)),
        }
        top_c, bot_c = env_palettes[self.runway_env]
        draw_gradient_rect(self.screen, pygame.Rect(0, 0, w, h), top_c, bot_c)

        # Catwalk perspective floor
        floor_pts = [(w // 2 - 90, 180), (w // 2 + 90, 180), (w // 2 + 320, h), (w // 2 - 320, h)]
        pygame.draw.polygon(self.screen, (248, 240, 245), floor_pts)
        pygame.draw.lines(self.screen, UI_GOLD, True, floor_pts, 3)

        # Spotlights
        spot_surf = pygame.Surface((w, h), pygame.SRCALPHA)
        sway = math.sin(time.time() * 1.4) * 40
        pygame.draw.polygon(spot_surf, (255, 248, 230, 48), [(w // 3, 0), (w // 3 + 40, 0), (w // 2 + 140 + sway, h), (w // 2 - 140 + sway, h)])
        pygame.draw.polygon(spot_surf, (248, 227, 236, 44), [(2 * w // 3 - 40, 0), (2 * w // 3, 0), (w // 2 + 140 - sway, h), (w // 2 - 140 - sway, h)])
        self.screen.blit(spot_surf, (0, 0))

        # Walking Model scaling
        scale = 0.45 + self.runway_progress * 0.57
        sway_x = int(math.sin(self.runway_progress * 26) * 5) if self.runway_walking else 0
        mh = int((h - 190) * scale)
        mw = int(mh * (420 / 760))
        box = pygame.Rect(w // 2 - mw // 2 + sway_x, int(190 + (h - 210 - mh) * self.runway_progress), mw, mh)
        runway_look = copy.deepcopy(self.look)
        if self.runway_pose:
            runway_look["model"]["pose"] = "hip"
        elif self.runway_walking:
            runway_look["model"]["pose"] = "runway"
        blit_model_fitted(self.screen, box, runway_look)

        if self.runway_flash_alpha > 0:
            fl = pygame.Surface((w, h), pygame.SRCALPHA)
            fl.fill((255, 255, 255, self.runway_flash_alpha))
            self.screen.blit(fl, (0, 0))

        # Top Bar
        pygame.draw.rect(self.screen, (25, 17, 30), (0, 0, w, 56))
        back_r = pygame.Rect(18, 11, 130, 34)
        draw_button(self.screen, back_r, "Back to Studio", self.ui, mouse_pos=mouse_pos)
        self.clickables.append((back_r, lambda: (self.audio.stop_music(), setattr(self, "mode", "STUDIO"))))

        envs = [("paris_palais", "Paris"), ("enchanted_palace", "Enchanted"), ("midnight_gala", "Met Gala"), ("golden_horizon", "Golden")]
        for i, (eid, elbl) in enumerate(envs):
            er = pygame.Rect(168 + i * 96, 11, 90, 34)
            draw_button(self.screen, er, elbl, self.ui, active=(self.runway_env == eid), mouse_pos=mouse_pos)
            self.clickables.append((er, lambda v=eid: setattr(self, "runway_env", v)))

        music_r = pygame.Rect(w - 134, 11, 116, 34)
        draw_button(self.screen, music_r, "Music On" if self.audio.music_playing else "Play Music", self.ui, mouse_pos=mouse_pos)
        self.clickables.append((music_r, self.audio.toggle_music))

        # Bottom Stage Controls
        pygame.draw.rect(self.screen, (25, 17, 30), (0, h - 62, w, 62))
        bx = w // 2 - 280
        controls = [
            ("Pause" if self.runway_walking else "Walk", lambda: setattr(self, "runway_walking", not self.runway_walking)),
            ("Walk Again", self._restart_runway),
            ("Strike Pose", lambda: setattr(self, "runway_pose", not self.runway_pose)),
            ("Flash", lambda: (self.audio.play_shutter(), setattr(self, "runway_flash_alpha", 210))),
            ("Applause", self.audio.play_applause),
        ]
        for i, (lbl, fn) in enumerate(controls):
            cr = pygame.Rect(bx + i * 112, h - 48, 104, 34)
            draw_button(self.screen, cr, lbl, self.ui, mouse_pos=mouse_pos)
            self.clickables.append((cr, fn))

        if self.active_challenge:
            sub_r = pygame.Rect(bx + 560, h - 48, 150, 34)
            draw_button(self.screen, sub_r, "Submit & Score", self.ui, primary=True, mouse_pos=mouse_pos)
            self.clickables.append((sub_r, self._judge_challenge))

        if self.runway_score_result:
            res = self.runway_score_result
            card = pygame.Rect(w - 360, h - 320, 336, 240)
            pygame.draw.rect(self.screen, UI_PEARL, card, border_radius=16)
            pygame.draw.rect(self.screen, UI_GOLD, card, 2, border_radius=16)
            self.screen.blit(self.ui.font_h2.render(f"Score: {res['totalScore']}/100", True, UI_INK), (card.x + 18, card.y + 16))
            self.screen.blit(self.ui.font_bold.render(f"Stars: {'★' * res['stars']}{'☆' * (3 - res['stars'])}   +{res['coinsEarned']} Coins", True, (140, 98, 57)), (card.x + 18, card.y + 48))
            metrics = f"Theme {res['themeMatch']}%  ·  Colour {res['colorCoordination']}%  ·  Creativity {res['creativity']}%"
            self.screen.blit(self.ui.font_small_b.render(metrics, True, UI_MUTED), (card.x + 18, card.y + 78))
            for idx, line in enumerate(res["feedback"]):
                self.screen.blit(self.ui.font_small.render(f"• {line[:48]}", True, UI_INK), (card.x + 18, card.y + 110 + idx * 22))
            if res["unlockedItem"]:
                self.screen.blit(self.ui.font_small_b.render(f"Unlocked: {res['unlockedItem']}", True, (125, 88, 144)), (card.x + 18, card.y + 190))

    def _restart_runway(self):
        self.runway_progress = 0.0
        self.runway_walking = True
        self.runway_pose = False
        self.runway_applause_fired = False

    def _judge_challenge(self):
        if not self.active_challenge:
            return
        res = evaluate_look_for_challenge(self.look, self.active_challenge)
        self.runway_score_result = res
        cid = self.active_challenge["id"]
        prev = self.progress["completedChallenges"].get(cid, {"bestScore": 0, "stars": 0})
        self.progress["completedChallenges"][cid] = {
            "bestScore": max(prev["bestScore"], res["totalScore"]),
            "stars": max(prev["stars"], res["stars"]),
        }
        self.progress["coins"] += res["coinsEarned"]
        self.progress["stars"] = sum(r["stars"] for r in self.progress["completedChallenges"].values())
        save_progress(self.progress)
        self.audio.play_applause()

    def _render_photo_studio(self, mouse_pos):
        w, h = self.screen.get_size()
        self.screen.fill(UI_PEARL)
        pygame.draw.rect(self.screen, UI_WHITE, (0, 0, w, 60))
        pygame.draw.line(self.screen, UI_BORDER, (0, 60), (w, 60), 1)

        back_r = pygame.Rect(24, 13, 86, 34)
        exp_r = pygame.Rect(w - 196, 13, 172, 34)
        draw_button(self.screen, back_r, "Back", self.ui, mouse_pos=mouse_pos)
        draw_button(self.screen, exp_r, "Export Portrait PNG", self.ui, primary=True, mouse_pos=mouse_pos)
        self.clickables.append((back_r, lambda: setattr(self, "mode", "COLLECTION" if self.photo_target_look else "STUDIO")))
        self.clickables.append((exp_r, self._export_photo_png))

        self.screen.blit(self.ui.font_h1.render("Photo Studio", True, UI_INK), (126, 14))

        # Left Portrait Preview
        frame = pygame.Rect(80, 90, min(460, w // 2 - 80), h - 130)
        bg_cols = {
            "salon": (UI_PEARL, UI_BLUSH),
            "atelier": ((252, 246, 236), UI_GOLD_LIGHT),
            "paris_runway": ((42, 31, 45), (25, 17, 30)),
            "enchanted_palace": (UI_LAVENDER, (217, 183, 214)),
        }
        c1, c2 = bg_cols[self.photo_bg]
        draw_gradient_rect(self.screen, frame, c1, c2)
        pygame.draw.rect(self.screen, UI_GOLD, frame, 2, border_radius=18)

        base_look = copy.deepcopy(self.photo_target_look or self.look)
        base_look["model"]["pose"] = self.photo_pose
        blit_model_fitted(self.screen, frame.inflate(-24, -24), base_look, zoom_face=self.photo_zoom)

        # Right Studio Controls
        ctrl = pygame.Rect(w // 2 + 20, 90, min(420, w // 2 - 60), h - 130)
        pygame.draw.rect(self.screen, UI_WHITE, ctrl, border_radius=16)
        pygame.draw.rect(self.screen, UI_BORDER, ctrl, 1, border_radius=16)

        b = InspectorBuilder(self.screen, ctrl, 0, self.ui, mouse_pos)
        b.section("Background Scene")
        b.option_grid([("salon", "Dressing Salon"), ("atelier", "Paris Atelier"), ("paris_runway", "Paris Runway"), ("enchanted_palace", "Crystal Palace")], self.photo_bg, lambda v: setattr(self, "photo_bg", v))
        b.section("Model Pose")
        b.option_grid([("classic", "Classic Poise"), ("hip", "Hand on Hip"), ("runway", "Catwalk Stride"), ("curtsy", "Gown Hold")], self.photo_pose, lambda v: setattr(self, "photo_pose", v))
        b.section("Studio Lighting")
        b.option_grid([("soft_daylight", "Soft Daylight"), ("golden_hour", "Golden Hour"), ("lavender_dream", "Lavender Dream"), ("runway_spotlight", "Spotlight")], self.photo_lighting, lambda v: setattr(self, "photo_lighting", v))
        b.toggle("Close-Up Portrait Framing", self.photo_zoom, lambda val: setattr(self, "photo_zoom", val))
        self.clickables.extend(b.click_actions)

    def _export_photo_png(self):
        os.makedirs(EXPORT_DIR, exist_ok=True)
        out_w, out_h = 840, 1200
        out_surf = pygame.Surface((out_w, out_h))
        bg_cols = {
            "salon": (UI_PEARL, UI_BLUSH),
            "atelier": ((252, 246, 236), UI_GOLD_LIGHT),
            "paris_runway": ((42, 31, 45), (25, 17, 30)),
            "enchanted_palace": (UI_LAVENDER, (217, 183, 214)),
        }
        c1, c2 = bg_cols[self.photo_bg]
        draw_gradient_rect(out_surf, pygame.Rect(0, 0, out_w, out_h), c1, c2)

        base_look = copy.deepcopy(self.photo_target_look or self.look)
        base_look["model"]["pose"] = self.photo_pose
        blit_model_fitted(out_surf, pygame.Rect(40, 40, out_w - 80, out_h - 100), base_look, zoom_face=self.photo_zoom)

        tint_map = {
            "soft_daylight": (255, 255, 255, 18),
            "golden_hour": (255, 215, 150, 38),
            "lavender_dream": (220, 198, 250, 35),
            "runway_spotlight": (25, 17, 30, 45),
        }
        tint = pygame.Surface((out_w, out_h), pygame.SRCALPHA)
        tint.fill(tint_map[self.photo_lighting])
        out_surf.blit(tint, (0, 0))

        wm = self.ui.font_h2.render("GlamVerse Atelier", True, UI_INK)
        out_surf.blit(wm, (out_w // 2 - wm.get_width() // 2, out_h - 46))

        filename = os.path.join(EXPORT_DIR, f"glamverse_{int(time.time())}.png")
        pygame.image.save(out_surf, filename)
        self.audio.play_shutter()
        self.show_toast(f"Exported PNG to glamverse_exports/")


if __name__ == "__main__":
    GlamVerseApp().run()
