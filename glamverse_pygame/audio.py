import array
import math
import random
import pygame


class GlamPygameAudio:
    def __init__(self):
        self.enabled = False
        self.music_playing = False
        self.music_channel = None
        self._chime_sounds = {}
        self._shutter_sound = None
        self._applause_sound = None
        self._music_loop_sound = None

        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
            self.enabled = True
            self._build_sounds()
        except Exception:
            self.enabled = False

    def _make_sound(self, samples):
        buf = array.array("h", samples)
        return pygame.mixer.Sound(buffer=buf)

    def _build_sounds(self):
        sr = 22050

        # Shutter click
        shutter_len = int(sr * 0.08)
        shutter_samples = []
        for i in range(shutter_len):
            env = math.exp(-i / (sr * 0.015))
            val = int(random.uniform(-1, 1) * env * 9000)
            shutter_samples.append(val)
        self._shutter_sound = self._make_sound(shutter_samples)

        # Applause burst (1.8s)
        app_len = int(sr * 1.8)
        app_samples = []
        for i in range(app_len):
            t = i / sr
            env = min(1.0, t / 0.25) * math.exp(-max(0.0, t - 0.5) / 0.9)
            clap_mod = 0.55 + 0.45 * math.sin(t * 28) * math.cos(t * 17)
            val = int(random.uniform(-1, 1) * env * clap_mod * 6500)
            app_samples.append(val)
        self._applause_sound = self._make_sound(app_samples)

        # Dreamy 4-chord arpeggio runway music loop (~4.0s)
        chords = [
            [349.23, 440.0, 523.25, 659.25],
            [293.66, 349.23, 440.0, 523.25],
            [233.08, 293.66, 349.23, 440.0],
            [261.63, 349.23, 392.0, 523.25],
        ]
        note_dur = 0.25
        total_notes = 16
        music_samples = []
        for n in range(total_notes):
            chord = chords[(n // 4) % 4]
            freq = chord[n % 4]
            bass = chord[0] / 2.0
            n_len = int(sr * note_dur)
            for i in range(n_len):
                t = i / sr
                env = min(1.0, t / 0.02) * math.exp(-t / 0.19)
                wave = math.sin(2 * math.pi * freq * t) * 0.65 + math.sin(2 * math.pi * bass * t) * 0.35
                music_samples.append(int(wave * env * 3600))
        self._music_loop_sound = self._make_sound(music_samples)

    def play_chime(self, semitone=0):
        if not self.enabled:
            return
        try:
            if semitone not in self._chime_sounds:
                sr = 22050
                dur = int(sr * 0.18)
                freq = 587.33 * (2 ** (semitone / 12.0))
                samples = []
                for i in range(dur):
                    t = i / sr
                    env = min(1.0, t / 0.015) * math.exp(-t / 0.08)
                    val = int(math.sin(2 * math.pi * freq * t) * env * 4200)
                    samples.append(val)
                self._chime_sounds[semitone] = self._make_sound(samples)
            self._chime_sounds[semitone].play()
        except Exception:
            pass

    def play_shutter(self):
        if self.enabled and self._shutter_sound:
            try:
                self._shutter_sound.play()
            except Exception:
                pass

    def play_applause(self):
        if self.enabled and self._applause_sound:
            try:
                self._applause_sound.play()
            except Exception:
                pass

    def start_music(self):
        if not self.enabled or not self._music_loop_sound or self.music_playing:
            return
        try:
            self.music_channel = self._music_loop_sound.play(loops=-1)
            self.music_playing = True
        except Exception:
            pass

    def stop_music(self):
        if self.music_channel:
            try:
                self.music_channel.stop()
            except Exception:
                pass
        self.music_playing = False

    def toggle_music(self):
        if self.music_playing:
            self.stop_music()
        else:
            self.start_music()
        return self.music_playing
