# ============================================
# KartDisplay – Haupt Display UI
# Pygame basiert, 1024x600 Pixel
# ============================================
import pygame
import sys
import time
import math
from config.settings import (
    DISPLAY_BREITE, DISPLAY_HOEHE, FPS,
    MAX_RPM, WARN_RPM, REDLINE_RPM
)

SCHWARZ     = (8,   8,  16)
WEISS       = (255, 255, 255)
ORANGE      = (255, 85,  0)
ORANGE_HELL = (255, 119, 51)
ROT         = (255, 0,   0)
GELB        = (255, 204, 0)
GRUEN       = (0,   255, 153)
BLAU        = (17,  153, 255)
LILA        = (187, 85,  255)
GRAU_DUNKEL = (12,  12,  28)
WARN_ROT    = (255, 10,  0)

class Display:
    def __init__(self, sensor_manager):
        pygame.init()
        pygame.font.init()
        self.sm     = sensor_manager
        self.breite = DISPLAY_BREITE
        self.hoehe  = DISPLAY_HOEHE
        self.fps    = FPS
        self.screen = pygame.display.set_mode(
            (self.breite, self.hoehe), pygame.FULLSCREEN
        )
        pygame.display.set_caption("KartDisplay")
        pygame.mouse.set_visible(False)
        self.clock = pygame.time.Clock()
        self._lade_fonts()

        self.TOPBAR_H = 44
        self.BOTBAR_H = 46
        self.BAR_H    = 160

        self.warn_ignoriert   = False
        self.warn_blink_an    = True
        self.warn_blink_timer = 0
        self.acc_modus_idx    = 0
        self.acc_modi = [
            {'label': '0-100 km/h',   'von': 0,   'bis': 100,  'typ': 'speed'},
            {'label': '0-50 km/h',    'von': 0,   'bis': 50,   'typ': 'speed'},
            {'label': '0-200 km/h',   'von': 0,   'bis': 200,  'typ': 'speed'},
            {'label': '100-150 km/h', 'von': 100, 'bis': 150,  'typ': 'speed'},
            {'label': '100-200 km/h', 'von': 100, 'bis': 200,  'typ': 'speed'},
            {'label': 'Viertel Meile','von': 0,   'bis': 402,  'typ': 'dist'},
            {'label': 'Halbe Meile',  'von': 0,   'bis': 805,  'typ': 'dist'},
            {'label': '1000m GPS',    'von': 0,   'bis': 1000, 'typ': 'dist'},
        ]
        self.acc_aktiv         = False
        self.acc_start_zeit    = None
        self.acc_start_distanz = 0.0
        self.acc_ergebnis      = None
        self.acc_historie      = []
        self.acc_phase         = 'warten'

        if self.sm.tasten:
            self.sm.tasten.registriere_callbacks(
                t1_kurz=self._taste1_kurz,
                t1_lang=self._taste1_lang,
                t2_kurz=self._taste2_kurz,
                t2_lang=self._taste2_lang,
                beide  =self._beide_tasten
            )
        print("Display gestartet!")

    def _lade_fonts(self):
        try:
            p = '/home/kart/kartdisplay/ui/'
            self.font_gross       = pygame.font.Font(p+'Orbitron-Bold.ttf', 88)
            self.font_gang        = pygame.font.Font(p+'Orbitron-Bold.ttf', 106)
            self.font_mittel      = pygame.font.Font(p+'Orbitron-Bold.ttf', 38)
            self.font_klein       = pygame.font.Font(p+'Orbitron-Bold.ttf', 16)
            self.font_winzig      = pygame.font.Font(p+'Orbitron-Bold.ttf', 12)
            self.font_label       = pygame.font.Font(p+'Rajdhani-Bold.ttf', 15)
            self.font_label_gross = pygame.font.Font(p+'Rajdhani-Bold.ttf', 22)
        except:
            print("Orbitron nicht gefunden, nutze Systemschrift")
            self.font_gross       = pygame.font.SysFont('monospace', 80, bold=True)
            self.font_gang        = pygame.font.SysFont('monospace', 100, bold=True)
            self.font_mittel      = pygame.font.SysFont('monospace', 34, bold=True)
            self.font_klein       = pygame.font.SysFont('monospace', 14, bold=True)
            self.font_winzig      = pygame.font.SysFont('monospace', 11)
            self.font_label       = pygame.font.SysFont('monospace', 13)
            self.font_label_gross = pygame.font.SysFont('monospace', 18)

    def _taste1_kurz(self):
        self.acc_modus_idx = (self.acc_modus_idx + 1) % len(self.acc_modi)
        self.acc_historie  = []
        self.acc_ergebnis  = None
        self.acc_aktiv     = False
        self.acc_phase     = 'warten'

    def _taste1_lang(self):
        self.warn_ignoriert = True

    def _taste2_kurz(self):
        self.sm.neue_runde()

    def _taste2_lang(self):
        self.acc_aktiv         = True
        self.acc_start_zeit    = None
        self.acc_ergebnis      = None
        self.acc_phase         = 'warten'
        self.acc_start_distanz = self.sm.get_daten()['distanz']

    def _beide_tasten(self):
        self.sm.reset_g_max()

    def _zeichne_hintergrund(self):
        self.screen.fill(SCHWARZ)
        s = 34
        h = s * math.sqrt(3) / 2
        for row in range(-1, int(self.hoehe / h) + 2):
            for col in range(-1, int(self.breite / (s * 1.5)) + 2):
                x = col * s * 1.5
                y = row * h + (0 if col % 2 == 0 else h / 2)
                punkte = []
                for i in range(6):
                    a = math.radians(60 * i - 30)
                    punkte.append((
                        x + s * 0.87 * math.cos(a),
                        y + s * 0.87 * math.sin(a)
                    ))
                pygame.draw.polygon(self.screen, (15, 12, 40), punkte, 1)

    def _zeichne_topbar(self, daten):
        pygame.draw.rect(self.screen, (8, 8, 20),
                         (0, 0, self.breite, self.TOPBAR_H))
        pygame.draw.line(self.screen, ORANGE,
                         (0, self.TOPBAR_H), (self.breite, self.TOPBAR_H), 2)

        items = [
            ('WASSERTEMP', f"{daten['wasser_temp']:.0f}°C",
             ROT if daten['wasser_temp'] >= 105 else GRUEN),
            ('OELTEMP',    f"{daten['oel_temp']:.0f}°C",
             ROT if daten['oel_temp'] >= 130 else GRUEN),
            ('OELDRUCK',   f"{daten['oeldruck']:.1f} bar",
             ROT if daten['oeldruck'] < 1.5 and daten['oeldruck'] > 0.1 else GRUEN),
            ('AUSSEN',     f"{daten['aussen_temp']:.0f}°C", WEISS),
            ('GPS',        'FIX' if daten['gps_fix'] else 'NO FIX',
             GRUEN if daten['gps_fix'] else ROT),
            ('WLAN',       'OK', GRUEN),
        ]

        x = 14
        for label, wert, farbe in items:
            lbl = self.font_winzig.render(label, True, (85, 85, 85))
            self.screen.blit(lbl, (x, 4))
            val = self.font_winzig.render(wert, True, farbe)
            self.screen.blit(val, (x, 4 + lbl.get_height() + 2))
            breite_item = max(lbl.get_width(), val.get_width())
            x += breite_item + 18
            pygame.draw.line(self.screen, (40, 40, 60),
                             (x - 9, 6), (x - 9, self.TOPBAR_H - 6), 1)

        uhrzeit = time.strftime('%H:%M:%S')
        clk = self.font_winzig.render(uhrzeit, True, (80, 80, 80))
        self.screen.blit(clk, (self.breite - clk.get_width() - 14,
                                self.TOPBAR_H // 2 - clk.get_height() // 2))

    def _zeichne_rpm_balken(self, rpm):
        x_start = 205
        breite  = self.breite - x_start
        hoehe   = self.BAR_H
        y_start = self.hoehe - self.BOTBAR_H - hoehe

        N     = 36
        gap   = 2
        pct   = min(rpm / MAX_RPM, 1.0)
        aktiv = int(pct * N)
        seg_w = int((breite - (N - 1) * gap) / N)
        min_h = 24
        max_h = hoehe

        for i in range(N):
            x       = x_start + i * (seg_w + gap)
            seg_pct = i / max(N - 1, 1)
            ist_an  = i < aktiv
            k        = 3.5
            exp_frac = (math.exp(k * seg_pct) - 1) / (math.exp(k) - 1)
            bar_h    = int(min_h + (max_h - min_h) * exp_frac)
            y        = y_start + hoehe - bar_h

            if ist_an:
                if seg_pct > 0.93:   farbe = ROT
                elif seg_pct > 0.82: farbe = GELB
                elif seg_pct > 0.55: farbe = ORANGE
                else:                farbe = ORANGE_HELL
            else:
                farbe = (30, 30, 50)

            pygame.draw.rect(self.screen, farbe, (x, y, seg_w, bar_h))

    def _zeichne_rpm_zahl(self, rpm):
        cx  = self.breite // 2
        y   = self.TOPBAR_H + 50
        txt = self.font_gross.render(str(round(rpm / 10) * 10), True, WEISS)
        self.screen.blit(txt, (cx - txt.get_width() // 2, y))
        lbl = self.font_label_gross.render('RPM', True, (100, 100, 100))
        self.screen.blit(lbl, (cx - lbl.get_width() // 2,
                                y + txt.get_height() + 2))

    def _gang_kontext(self, gang):
        if gang == 0:
            return '1', '2'
        elif gang == 1:
            return '', 'N'
        elif gang == 2:
            return 'N', '3'
        elif gang == 6:
            return '5', ''
        else:
            return str(gang - 1), str(gang + 1)

    def _zeichne_gang(self, gang):
        labels = ['N', '1', '2', '3', '4', '5', '6']
        cx     = self.breite // 2
        y      = self.TOPBAR_H + 158

        if gang == -1:
            blink_an = self.sm.blink_an
            if blink_an:
                txt = self.font_gang.render('?', True, GELB)
                self.screen.blit(txt, (cx - txt.get_width() // 2, y))
            lbl = self.font_label_gross.render(
                'GANG UNBEKANNT', True, GELB)
            self.screen.blit(lbl, (cx - lbl.get_width() // 2,
                                    y + self.font_gang.size('?')[1] + 2))
            return

        label = labels[min(gang, 6)]
        farbe = GRUEN if label == 'N' else ORANGE
        txt   = self.font_gang.render(label, True, farbe)
        self.screen.blit(txt, (cx - txt.get_width() // 2, y))

        vorher, naechster = self._gang_kontext(gang)
        kontext = ''
        if vorher:
            kontext += f"{vorher} <"
        kontext += ' '
        if naechster:
            kontext += f"> {naechster}"
        kontext = kontext.strip()

        ctx = self.font_label_gross.render(kontext, True, (100, 100, 100))
        self.screen.blit(ctx, (cx - ctx.get_width() // 2,
                                y + txt.get_height() + 2))
        gl = self.font_label_gross.render('GANG', True, (70, 70, 70))
        self.screen.blit(gl, (cx - gl.get_width() // 2,
                               y + txt.get_height() + ctx.get_height() + 6))

    def _zeichne_info_box(self, x, y, breite, hoehe,
                           label, wert, einheit='',
                           akzent=ORANGE, rechts=False,
                           wert_farbe=WEISS):
        pygame.draw.rect(self.screen, GRAU_DUNKEL,
                         (x, y, breite, hoehe), border_radius=5)
        pygame.draw.rect(self.screen, (30, 30, 50),
                         (x, y, breite, hoehe), 1, border_radius=5)
        if rechts:
            pygame.draw.rect(self.screen, akzent,
                             (x + breite - 2, y, 2, hoehe), border_radius=2)
        else:
            pygame.draw.rect(self.screen, akzent,
                             (x, y, 2, hoehe), border_radius=2)

        lbl   = self.font_label.render(label, True, (80, 80, 80))
        lbl_x = x + breite - lbl.get_width() - 8 if rechts else x + 8
        self.screen.blit(lbl, (lbl_x, y + 4))

        val   = self.font_klein.render(str(wert), True, wert_farbe)
        val_x = x + breite - val.get_width() - 8 if rechts else x + 8
        self.screen.blit(val, (val_x, y + 18))

        if einheit:
            ein = self.font_label.render(einheit, True, (80, 80, 80))
            self.screen.blit(ein, (val_x + val.get_width() + 3, y + 22))

    def _zeichne_linke_seite(self, daten):
        x   = 0
        y   = self.TOPBAR_H + 4
        w   = 205
        pad = 5

        g_hoehe = 190
        self._zeichne_g_kreis(
            x + pad, y, w - pad * 2, g_hoehe,
            daten['g_lateral'], daten['g_longitudinal'],
            daten['max_g_lateral'], daten['max_g_longi']
        )
        y += g_hoehe + 5
        panel_h = self.hoehe - self.BOTBAR_H - y
        self._zeichne_acc_panel(x + pad, y, w - pad * 2, panel_h, daten)

    def _zeichne_g_kreis(self, x, y, breite, hoehe,
                          g_lat, g_lon, max_lat, max_lon):
        pygame.draw.rect(self.screen, GRAU_DUNKEL,
                         (x, y, breite, hoehe), border_radius=5)
        cx = x + breite // 2
        cy = y + hoehe // 2
        r  = min(breite, hoehe) // 2 - 10

        for frac in [1.0, 0.66, 0.33]:
            pygame.draw.circle(self.screen, (30, 30, 55),
                               (cx, cy), int(r * frac), 1)
        pygame.draw.line(self.screen, (30, 30, 55),
                         (cx - r - 3, cy), (cx + r + 3, cy), 1)
        pygame.draw.line(self.screen, (30, 30, 55),
                         (cx, cy - r - 3), (cx, cy + r + 3), 1)

        lbl_2g = self.font_label.render('2G', True, (60, 60, 80))
        lbl_1g = self.font_label.render('1G', True, (60, 60, 80))
        self.screen.blit(lbl_2g, (cx - 8, cy - r + 2))
        self.screen.blit(lbl_1g, (cx - 8, cy - int(r * 0.66) + 2))

        max_g   = 2.5
        dot_x   = cx + int((g_lat / max_g) * r)
        dot_y   = cy - int((g_lon / max_g) * r)
        dot_x   = max(x + 4, min(x + breite - 4, dot_x))
        dot_y   = max(y + 4, min(y + hoehe - 4, dot_y))
        mag     = math.sqrt(g_lat**2 + g_lon**2) / max_g
        dot_col = ROT if mag > 0.8 else GELB if mag > 0.5 else LILA

        pygame.draw.circle(self.screen, dot_col, (dot_x, dot_y), 9)
        pygame.draw.circle(self.screen, WEISS,   (dot_x, dot_y), 4)

        max_txt = self.font_label.render(
            f"Max: {abs(max_lat):.1f}G / {abs(max_lon):.1f}G", True, LILA)
        self.screen.blit(max_txt, (x + 4, y + hoehe - 16))
        g_lbl = self.font_label.render('G-KRAFT', True, (60, 60, 80))
        self.screen.blit(g_lbl, (x + 4, y + 4))

    def _zeichne_acc_panel(self, x, y, breite, hoehe, daten):
        pygame.draw.rect(self.screen, GRAU_DUNKEL,
                         (x, y, breite, hoehe), border_radius=5)
        pygame.draw.rect(self.screen, (30, 30, 50),
                         (x, y, breite, hoehe), 1, border_radius=5)
        pygame.draw.rect(self.screen, BLAU,
                         (x, y, 2, hoehe), border_radius=2)

        modus = self.acc_modi[self.acc_modus_idx]

        lbl = self.font_label.render('BESCHLEUNIGUNG', True, (60, 60, 80))
        self.screen.blit(lbl, (x + 8, y + 5))
        mod = self.font_label.render(modus['label'] + ' >', True, BLAU)
        self.screen.blit(mod, (x + 8, y + 5 + lbl.get_height() + 2))

        if self.acc_ergebnis:
            val_str = f"{self.acc_ergebnis:.2f}"
        elif self.acc_aktiv and self.acc_start_zeit:
            val_str = f"{time.time() - self.acc_start_zeit:.2f}"
        else:
            val_str = "-.--"

        val_y = y + 5 + lbl.get_height() + 2 + mod.get_height() + 4
        val   = self.font_mittel.render(val_str, True, BLAU)
        self.screen.blit(val, (x + 8, val_y))
        s_lbl = self.font_label.render('s', True, BLAU)
        self.screen.blit(s_lbl, (x + 8 + val.get_width() + 3,
                                  val_y + val.get_height() - s_lbl.get_height()))

        bar_y = val_y + val.get_height() + 6
        if self.acc_aktiv:
            spd = daten['geschwindigkeit']
            if modus['typ'] == 'speed':
                pct = min((spd - modus['von']) /
                          max(modus['bis'] - modus['von'], 1), 1.0)
            else:
                dist = daten['distanz'] - self.acc_start_distanz
                pct  = min(dist / modus['bis'], 1.0)
            pct   = max(0.0, pct)
            bar_w = int((breite - 16) * pct)
            pygame.draw.rect(self.screen, (20, 40, 60),
                             (x + 8, bar_y, breite - 16, 3))
            if bar_w > 0:
                pygame.draw.rect(self.screen, BLAU,
                                 (x + 8, bar_y, bar_w, 3))

        hy     = bar_y + 10
        max_hy = y + hoehe - 8
        for i, eintrag in enumerate(reversed(self.acc_historie[-8:])):
            if hy + 16 > max_hy:
                break
            farbe = BLAU if i == 0 else (60, 60, 80)
            num   = self.font_label.render(
                f"#{len(self.acc_historie) - i}", True, farbe)
            zeit  = self.font_label.render(
                f"{eintrag:.2f} s", True, farbe)
            self.screen.blit(num,  (x + 8, hy))
            self.screen.blit(zeit, (x + breite - zeit.get_width() - 8, hy))
            hy += 18

    def _zeichne_rechte_seite(self, daten):
        x   = self.breite - 205
        y   = self.TOPBAR_H + 4
        w   = 205
        pad = 5

        self._zeichne_info_box(
            x + pad, y, w - pad * 2, 60,
            'GESCHWINDIGKEIT',
            f"{daten['geschwindigkeit']:.0f} km/h",
            '', BLAU, rechts=True
        )
        y += 65

        self._zeichne_info_box(
            x + pad, y, w - pad * 2, 42,
            'RUNDE', str(daten['aktuelle_runde']),
            '', BLAU
        )
        y += 47

        sess     = daten['session_zeit']
        sess_str = f"{int(sess/60):02d}:{int(sess%60):02d}"
        self._zeichne_info_box(
            x + pad, y, w - pad * 2, 42,
            'SESSION', sess_str, '', GRUEN
        )
        y += 47

        if daten['beste_zeit']:
            bz     = daten['beste_zeit']
            bz_str = (f"{int(bz/60)}:"
                      f"{int(bz%60):02d}."
                      f"{int((bz%1)*1000):03d}")
        else:
            bz_str = "-:---.---"
        self._zeichne_info_box(
            x + pad, y, w - pad * 2, 42,
            'BESTZEIT', bz_str, '', LILA
        )

    def _zeichne_botbar(self, daten):
        y = self.hoehe - self.BOTBAR_H
        pygame.draw.rect(self.screen, (8, 8, 20),
                         (0, y, self.breite, self.BOTBAR_H))
        pygame.draw.line(self.screen, (30, 30, 50),
                         (0, y), (self.breite, y), 1)

        rz     = daten['rundenzeit']
        rz_str = (f"{int(rz/60)}:"
                  f"{int(rz%60):02d}."
                  f"{int((rz%1)*1000):03d}")

        rn_lbl = self.font_label.render('RUNDE', True, (60, 60, 80))
        self.screen.blit(rn_lbl, (14, y + 5))
        rn_val = self.font_klein.render(
            str(daten['aktuelle_runde']), True, (180, 180, 180))
        self.screen.blit(rn_val, (14, y + 20))

        rz_lbl = self.font_label.render('RUNDENZEIT', True, (60, 60, 80))
        self.screen.blit(rz_lbl, (120, y + 5))
        rz_txt = self.font_klein.render(rz_str, True, ORANGE)
        self.screen.blit(rz_txt, (120, y + 20))

        temp_ok  = not daten['warnungen']
        ts_farbe = GRUEN if temp_ok else ROT
        ts_txt   = self.font_label.render(
            'TEMP OK' if temp_ok else 'ALARM', True, ts_farbe)
        self.screen.blit(ts_txt, (
            self.breite - ts_txt.get_width() - 14,
            y + self.BOTBAR_H // 2 - ts_txt.get_height() // 2))

    def _zeichne_warnung(self, warnungen):
        if not warnungen or self.warn_ignoriert:
            return
        jetzt = time.time()
        if jetzt - self.warn_blink_timer > 0.42:
            self.warn_blink_an    = not self.warn_blink_an
            self.warn_blink_timer = jetzt

        overlay = pygame.Surface((self.breite, self.hoehe), pygame.SRCALPHA)
        alpha   = 90 if self.warn_blink_an else 20
        overlay.fill((255, 10, 0, alpha))
        self.screen.blit(overlay, (0, 0))

        if self.warn_blink_an:
            warn_txt = self.font_gross.render('WARNUNG', True, WARN_ROT)
            self.screen.blit(warn_txt, (
                self.breite // 2 - warn_txt.get_width() // 2, 160))
            detail = self.font_klein.render(
                warnungen[0], True, (255, 100, 68))
            self.screen.blit(detail, (
                self.breite // 2 - detail.get_width() // 2, 270))
            hint = self.font_label.render(
                'Taste 1 lang druecken zum Ignorieren',
                True, (180, 80, 60))
            self.screen.blit(hint, (
                self.breite // 2 - hint.get_width() // 2, 300))

    def _zeichne_redline(self, rpm):
        if rpm < WARN_RPM:
            return
        # Synchron mit LED Blink-Takt
        if self.sm.blink_an:
            overlay = pygame.Surface(
                (self.breite, self.hoehe), pygame.SRCALPHA)
            overlay.fill((255, 68, 0, 80))
            self.screen.blit(overlay, (0, 0))
            inv = pygame.Surface(
                (self.breite, self.hoehe), pygame.SRCALPHA)
            inv.fill((255, 255, 255, 30))
            self.screen.blit(inv, (0, 0))

    def _update_acc(self, daten):
        if not self.acc_aktiv:
            return
        modus = self.acc_modi[self.acc_modus_idx]
        spd   = daten['geschwindigkeit']
        dist  = daten['distanz']

        if modus['typ'] == 'speed':
            if self.acc_phase == 'warten' and spd >= modus['von']:
                self.acc_start_zeit = time.time()
                self.acc_phase      = 'messen'
            elif self.acc_phase == 'messen' and spd >= modus['bis']:
                ergebnis = time.time() - self.acc_start_zeit
                self.acc_ergebnis = ergebnis
                self.acc_historie.append(ergebnis)
                self.acc_aktiv = False
                self.acc_phase = 'warten'
        else:
            if self.acc_phase == 'warten':
                self.acc_start_zeit    = time.time()
                self.acc_start_distanz = dist
                self.acc_phase         = 'messen'
            elif self.acc_phase == 'messen':
                if dist - self.acc_start_distanz >= modus['bis']:
                    ergebnis = time.time() - self.acc_start_zeit
                    self.acc_ergebnis = ergebnis
                    self.acc_historie.append(ergebnis)
                    self.acc_aktiv = False
                    self.acc_phase = 'warten'

    def run(self):
        print("Display Hauptschleife gestartet")
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self._beenden()
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        self._beenden()
                    elif event.key == pygame.K_r:
                        self.sm.neue_runde()
                    elif event.key == pygame.K_w:
                        self.warn_ignoriert = not self.warn_ignoriert
                    elif event.key == pygame.K_a:
                        self.acc_aktiv    = True
                        self.acc_phase    = 'warten'
                        self.acc_ergebnis = None

            daten = self.sm.get_daten()

            if not daten['warnungen']:
                self.warn_ignoriert = False

            self._update_acc(daten)

            self._zeichne_hintergrund()
            self._zeichne_topbar(daten)
            self._zeichne_rpm_zahl(daten['rpm'])
            self._zeichne_gang(daten['gang'])
            self._zeichne_rpm_balken(daten['rpm'])
            self._zeichne_linke_seite(daten)
            self._zeichne_rechte_seite(daten)
            self._zeichne_botbar(daten)
            self._zeichne_redline(daten['rpm'])
            if daten['warnungen']:
                self._zeichne_warnung(daten['warnungen'])

            pygame.display.flip()
            self.clock.tick(self.fps)

    def _beenden(self):
        if hasattr(self.sm, 'leds') and self.sm.leds:
            self.sm.leds.mcp.alle_aus()
        pygame.quit()
        sys.exit()
