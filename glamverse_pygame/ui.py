import colorsys
import pygame
from data import UI_BLUSH, UI_BORDER, UI_GOLD, UI_INK, UI_LAVENDER, UI_MUTED, UI_PEARL, UI_WHITE, hex_to_rgb, rgb_to_hex


class UIContext:
    def __init__(self):
        self.font_title = pygame.font.SysFont("georgia", 46, bold=True)
        self.font_h1 = pygame.font.SysFont("georgia", 28, bold=True)
        self.font_h2 = pygame.font.SysFont("georgia", 20, bold=True)
        self.font_italic = pygame.font.SysFont("georgia", 24, italic=True)
        self.font_body = pygame.font.SysFont("arial", 14)
        self.font_bold = pygame.font.SysFont("arial", 14, bold=True)
        self.font_small = pygame.font.SysFont("arial", 12)
        self.font_small_b = pygame.font.SysFont("arial", 12, bold=True)


def draw_button(surf, rect, label, ui, primary=False, active=False, danger=False, mouse_pos=(0, 0), radius=10):
    hovered = rect.collidepoint(mouse_pos)
    if danger:
        bg = (155, 35, 53) if hovered else (255, 245, 246)
        fg = UI_WHITE if hovered else (155, 35, 53)
        border = (155, 35, 53)
    elif primary or active:
        bg = (63, 46, 68) if hovered else UI_INK
        fg = UI_PEARL
        border = UI_INK
    else:
        bg = UI_BLUSH if hovered else UI_WHITE
        fg = UI_INK
        border = UI_GOLD if hovered else UI_BORDER

    pygame.draw.rect(surf, bg, rect, border_radius=radius)
    pygame.draw.rect(surf, border, rect, 1, border_radius=radius)
    txt = ui.font_bold.render(label, True, fg)
    # Clip text safely inside button
    if txt.get_width() > rect.width - 12:
        txt = ui.font_small_b.render(label, True, fg)
    surf.blit(txt, (rect.centerx - txt.get_width() // 2, rect.centery - txt.get_height() // 2))
    return rect


class InspectorBuilder:
    """Helper that lays out scrollable controls in the right inspector panel and captures click/drag targets."""

    def __init__(self, surf, viewport_rect, scroll_y, ui, mouse_pos):
        self.surf = surf
        self.viewport = viewport_rect
        self.scroll_y = scroll_y
        self.ui = ui
        self.mouse_pos = mouse_pos
        self.y = viewport_rect.y + 12 - scroll_y
        self.content_height = 0
        self.click_actions = []
        self.sliders = []

    def _visible(self, rect):
        return rect.bottom >= self.viewport.y and rect.top <= self.viewport.bottom

    def section(self, title):
        self.y += 6
        r = pygame.Rect(self.viewport.x + 14, self.y, self.viewport.width - 28, 20)
        if self._visible(r):
            txt = self.ui.font_small_b.render(title, True, UI_MUTED)
            self.surf.blit(txt, r.topleft)
        self.y += 24
        self.content_height = max(self.content_height, self.y - self.viewport.y + self.scroll_y)

    def option_grid(self, options, current_val, on_select, cols=2):
        pad = 6
        usable_w = self.viewport.width - 28
        btn_w = (usable_w - pad * (cols - 1)) // cols
        btn_h = 32
        for idx, (opt_id, opt_label) in enumerate(options):
            col_i = idx % cols
            row_i = idx // cols
            bx = self.viewport.x + 14 + col_i * (btn_w + pad)
            by = self.y + row_i * (btn_h + pad)
            r = pygame.Rect(bx, by, btn_w, btn_h)
            if self._visible(r):
                draw_button(
                    self.surf,
                    r,
                    opt_label,
                    self.ui,
                    active=(opt_id == current_val),
                    mouse_pos=self.mouse_pos,
                    radius=8,
                )
                self.click_actions.append((r, lambda v=opt_id: on_select(v)))
        rows = (len(options) + cols - 1) // cols
        self.y += rows * (btn_h + pad) + 6
        self.content_height = max(self.content_height, self.y - self.viewport.y + self.scroll_y)

    def action_grid(self, items, on_click, cols=2):
        pad = 6
        usable_w = self.viewport.width - 28
        btn_w = (usable_w - pad * (cols - 1)) // cols
        btn_h = 30
        for idx, (item_id, label) in enumerate(items):
            col_i = idx % cols
            row_i = idx // cols
            bx = self.viewport.x + 14 + col_i * (btn_w + pad)
            by = self.y + row_i * (btn_h + pad)
            r = pygame.Rect(bx, by, btn_w, btn_h)
            if self._visible(r):
                draw_button(self.surf, r, label, self.ui, mouse_pos=self.mouse_pos, radius=8)
                self.click_actions.append((r, lambda v=item_id: on_click(v)))
        rows = (len(items) + cols - 1) // cols
        self.y += rows * (btn_h + pad) + 6
        self.content_height = max(self.content_height, self.y - self.viewport.y + self.scroll_y)

    def color_row(self, label, current_hex, swatches, on_change, on_open_picker):
        r_lbl = pygame.Rect(self.viewport.x + 14, self.y, self.viewport.width - 28, 22)
        pick_r = pygame.Rect(self.viewport.right - 98, self.y - 2, 84, 22)
        if self._visible(r_lbl):
            t = self.ui.font_small_b.render(label, True, UI_INK)
            self.surf.blit(t, r_lbl.topleft)
            pygame.draw.rect(self.surf, UI_WHITE, pick_r, border_radius=6)
            pygame.draw.rect(self.surf, UI_GOLD, pick_r, 1, border_radius=6)
            pygame.draw.circle(self.surf, hex_to_rgb(current_hex), (pick_r.x + 12, pick_r.centery), 6)
            pt = self.ui.font_small.render("Custom", True, UI_INK)
            self.surf.blit(pt, (pick_r.x + 24, pick_r.y + 4))
            self.click_actions.append((pick_r, lambda: on_open_picker(label, current_hex, on_change)))
        self.y += 26

        sw_size = 24
        gap = 6
        per_row = max(1, (self.viewport.width - 28) // (sw_size + gap))
        for idx, sw in enumerate(swatches):
            hex_val = sw[1] if isinstance(sw, tuple) else sw
            col_i = idx % per_row
            row_i = idx // per_row
            sx = self.viewport.x + 14 + col_i * (sw_size + gap)
            sy = self.y + row_i * (sw_size + gap)
            sr = pygame.Rect(sx, sy, sw_size, sw_size)
            if self._visible(sr):
                cx, cy = sr.center
                pygame.draw.circle(self.surf, hex_to_rgb(hex_val), (cx, cy), 11)
                if hex_val.lower() == current_hex.lower():
                    pygame.draw.circle(self.surf, UI_INK, (cx, cy), 12, 2)
                else:
                    pygame.draw.circle(self.surf, UI_BORDER, (cx, cy), 11, 1)
                self.click_actions.append((sr, lambda h=hex_val: on_change(h)))
        rows = (len(swatches) + per_row - 1) // per_row
        self.y += rows * (sw_size + gap) + 8
        self.content_height = max(self.content_height, self.y - self.viewport.y + self.scroll_y)

    def slider(self, label, value, min_v, max_v, on_change, suffix="%"):
        r = pygame.Rect(self.viewport.x + 14, self.y, self.viewport.width - 28, 42)
        if self._visible(r):
            t1 = self.ui.font_small_b.render(label, True, UI_INK)
            disp = f"{int(value * 100)}%" if suffix == "%" else f"{value:.2f}{suffix}"
            t2 = self.ui.font_small.render(disp, True, UI_MUTED)
            self.surf.blit(t1, (r.x, r.y))
            self.surf.blit(t2, (r.right - t2.get_width(), r.y))

            track = pygame.Rect(r.x, r.y + 22, r.width, 6)
            pygame.draw.rect(self.surf, UI_LAVENDER, track, border_radius=3)
            norm = max(0.0, min(1.0, (value - min_v) / max(0.0001, max_v - min_v)))
            fill_w = int(track.width * norm)
            if fill_w > 0:
                pygame.draw.rect(self.surf, UI_GOLD, (track.x, track.y, fill_w, 6), border_radius=3)
            kx = track.x + fill_w
            pygame.draw.circle(self.surf, UI_WHITE, (kx, track.centery), 8)
            pygame.draw.circle(self.surf, UI_GOLD, (kx, track.centery), 8, 2)
            hit = pygame.Rect(track.x - 6, track.y - 10, track.width + 12, 26)
            self.sliders.append((hit, min_v, max_v, on_change))
        self.y += 46
        self.content_height = max(self.content_height, self.y - self.viewport.y + self.scroll_y)

    def toggle(self, label, checked, on_toggle):
        r = pygame.Rect(self.viewport.x + 14, self.y, self.viewport.width - 28, 32)
        if self._visible(r):
            pygame.draw.rect(self.surf, UI_WHITE, r, border_radius=8)
            pygame.draw.rect(self.surf, UI_BORDER, r, 1, border_radius=8)
            t = self.ui.font_small_b.render(label, True, UI_INK)
            self.surf.blit(t, (r.x + 10, r.centery - t.get_height() // 2))
            pill = pygame.Rect(r.right - 46, r.centery - 10, 36, 20)
            pygame.draw.rect(self.surf, UI_INK if checked else UI_BORDER, pill, border_radius=10)
            kx = pill.right - 10 if checked else pill.x + 10
            pygame.draw.circle(self.surf, UI_WHITE, (kx, pill.centery), 7)
            self.click_actions.append((r, lambda: on_toggle(not checked)))
        self.y += 38
        self.content_height = max(self.content_height, self.y - self.viewport.y + self.scroll_y)


class ColorPickerModal:
    """Interactive unlimited HSV color picker modal."""

    def __init__(self, title, initial_hex, on_apply):
        self.title = title
        self.on_apply = on_apply
        r, g, b = hex_to_rgb(initial_hex)
        h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
        self.hue = h
        self.sat = s
        self.val = v
        self._sv_surf = None
        self._cached_hue = -1
        self._hue_surf = None

    def current_hex(self):
        r, g, b = colorsys.hsv_to_rgb(self.hue, self.sat, self.val)
        return rgb_to_hex((r * 255, g * 255, b * 255))

    def draw_and_handle(self, surf, ui, mouse_pos):
        w, h = surf.get_size()
        dim = pygame.Surface((w, h), pygame.SRCALPHA)
        dim.fill((42, 31, 45, 130))
        surf.blit(dim, (0, 0))

        box = pygame.Rect(w // 2 - 190, h // 2 - 195, 380, 390)
        pygame.draw.rect(surf, UI_PEARL, box, border_radius=16)
        pygame.draw.rect(surf, UI_GOLD, box, 2, border_radius=16)

        t = ui.font_h2.render(f"Colour Picker — {self.title}", True, UI_INK)
        surf.blit(t, (box.x + 20, box.y + 18))

        sv_rect = pygame.Rect(box.x + 20, box.y + 56, 290, 220)
        hue_rect = pygame.Rect(box.x + 324, box.y + 56, 34, 220)

        if self._sv_surf is None or abs(self._cached_hue - self.hue) > 0.005:
            self._cached_hue = self.hue
            sv = pygame.Surface((145, 110))
            for x in range(145):
                s = x / 144.0
                for y in range(110):
                    v = 1.0 - y / 109.0
                    rr, gg, bb = colorsys.hsv_to_rgb(self.hue, s, v)
                    sv.set_at((x, y), (int(rr * 255), int(gg * 255), int(bb * 255)))
            self._sv_surf = pygame.transform.smoothscale(sv, sv_rect.size)

        if self._hue_surf is None:
            hs = pygame.Surface((1, 220))
            for y in range(220):
                rr, gg, bb = colorsys.hsv_to_rgb(y / 219.0, 1.0, 1.0)
                hs.set_at((0, y), (int(rr * 255), int(gg * 255), int(bb * 255)))
            self._hue_surf = pygame.transform.scale(hs, hue_rect.size)

        surf.blit(self._sv_surf, sv_rect.topleft)
        pygame.draw.rect(surf, UI_BORDER, sv_rect, 1)
        surf.blit(self._hue_surf, hue_rect.topleft)
        pygame.draw.rect(surf, UI_BORDER, hue_rect, 1)

        # Indicators
        px = sv_rect.x + int(self.sat * sv_rect.width)
        py = sv_rect.y + int((1.0 - self.val) * sv_rect.height)
        pygame.draw.circle(surf, UI_WHITE, (px, py), 7, 2)
        pygame.draw.circle(surf, UI_INK, (px, py), 8, 1)

        hy = hue_rect.y + int(self.hue * hue_rect.height)
        pygame.draw.rect(surf, UI_WHITE, (hue_rect.x - 2, hy - 3, hue_rect.width + 4, 6), 2)

        # Preview & Buttons
        cur_hex = self.current_hex()
        pygame.draw.rect(surf, hex_to_rgb(cur_hex), (box.x + 20, box.y + 294, 48, 32), border_radius=8)
        pygame.draw.rect(surf, UI_BORDER, (box.x + 20, box.y + 294, 48, 32), 1, border_radius=8)
        ht = ui.font_bold.render(cur_hex, True, UI_INK)
        surf.blit(ht, (box.x + 78, box.y + 302))

        cancel_r = pygame.Rect(box.right - 190, box.bottom - 52, 80, 34)
        apply_r = pygame.Rect(box.right - 100, box.bottom - 52, 80, 34)
        draw_button(surf, cancel_r, "Cancel", ui, mouse_pos=mouse_pos)
        draw_button(surf, apply_r, "Apply", ui, primary=True, mouse_pos=mouse_pos)

        return sv_rect, hue_rect, cancel_r, apply_r
